#include <ctype.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include "client.h"

#define SLOTS 16
#define LOCAL 96
#define NAME 16
#define LABELS 256
#define EOL 155
#define EQ(a,b) (strcmp((a),(b))==0)
typedef struct {
    char name[NAME+1], type;
    word handle, count, index, cols;
    char value[LABELS], error[80];
} Symbol;
typedef struct { char type, data[LOCAL+1]; } Scalar;

char line[126];
extern byte input(void);
extern void __fastcall__ put(byte c);
static Symbol vars[SLOTS], temp;
static Scalar value, affected, inserted;
static char sql_text[126], sql_error[161], command[126], number[16];
static word elapsed, sql_code;
static byte lines, width, paging, cancelled;
static char database[NAME+1]="demo", schema[100];
static char *dest;
static Symbol *target;
static byte assigning;
static char *err;
static word starts[16];
static byte selection[16];

static char *trim(char *s)
{
    char *end;
    while (*s==' ') ++s;
    end=s+strlen(s);
    while (end>s && end[-1]==' ') *--end=0;
    return s;
}

static void newline(void)
{
    const char *p;
    if (cancelled) return;
    put(EOL);
    width=0;
    if (paging && ++lines>=18) {
        p="RETURN more, Q cancel ";
        while (*p) put(*p++);
        if (!input()) cancelled=1;
        else {
            char *answer=trim(line);
            if (strncmp(answer,"RETURN more, Q cancel",21)==0) answer=trim(answer+21);
            if (*answer=='Q' || *answer=='q') cancelled=1;
        }
        lines=0;
    }
}

static void emit(byte c)
{
    if (width==36) newline();
    if (!cancelled) {
        put(c);
        ++width;
    }
}

static void print(const char *s)
{
    while (*s && !cancelled) emit(*s++);
}

static void escaped(byte c)
{
    static const char hex[]="0123456789ABCDEF";
    if (c<32 || c>126) {
        print("\\x");
        emit(hex[c>>4]); emit(hex[c&15]);
    } else {
        if (c=='"' || c=='\\' || c==',') emit('\\');
        emit(c);
    }
}

static char *decimal(word n) { return utoa(n,number,10); }
static void separator(void) { print(", "); }

static byte fail(char *message)
{
    err=message;
    return 0;
}

static byte identifier(char *s)
{
    if (!isalpha(*s) && *s!='_') return 0;
    if (strlen(s)>NAME) return 0;
    while (*s) {
        if (!isalnum(*s) && *s!='_') return 0;
        ++s;
    }
    return 1;
}

static Symbol *find(char *s, byte create)
{
    byte i;
    Symbol *slot=NULL;
    for (i=0;i<SLOTS;++i) {
        if (!vars[i].name[0]) slot=vars+i;
        else if (EQ(vars[i].name,s)) return vars+i;
    }
    return create ? slot : NULL;
}

static byte integer(char *s, long *out)
{
    char *p=s;
    byte negative=*p=='-';
    unsigned long n=0;
    if (negative) ++p;
    if (!*p) return fail("Integer required");
    while (*p) {
        if (!isdigit(*p)) return fail("Integer required");
        if (n>214748364UL || (n==214748364UL && *p>(negative?'8':'7')))
            return fail("Integer overflow");
        n=n*10+(*p++-'0');
    }
    *out=negative ? (long)(0UL-n) : (long)n;
    return 1;
}

static byte assign_value(char type, char *data)
{
    long n;
    if (strlen(data)>LOCAL) return fail("Local string too long");
    if (type=='I' && !integer(data,&n)) return 0;
    value.type=type;
    strcpy(value.data,data);
    return 1;
}

static void display(char type, char *s)
{
    if (type=='N') print("NULL");
    else if (type=='T') {
        if (!*s) print("\"\"");
        while (*s) escaped(*s++);
    } else print(s);
}

static byte scalar(char type, char *s)
{
    if (assigning) return assign_value(type,s);
    display(type,s);
    return 1;
}

static byte numeric(word n) { return scalar('I',decimal(n)); }

static byte field(Scalar *copy)
{
    char type=get_byte();
    word n=get_word(), i;
    byte c;
    if (!online || n>reply.length-offset) return fail(diagnostic);
    if (copy) {
        if (n>LOCAL) return fail("Local string too long");
        if (type=='B' || type=='F') return fail("Cannot copy field to local");
        copy->type=type;
    } else if (type=='B') {
        print("<BLOB "); print(decimal(n)); emit('>');
        offset+=n;
        return 1;
    } else if (type=='N') print("NULL");
    else if (!n) print("\"\"");
    for (i=0;i<n && !cancelled;++i) {
        c=get_byte();
        if (!online) return fail(diagnostic);
        if (copy) {
            if (c<32 || c>126) return fail("Local requires ASCII");
            copy->data[i]=c;
        } else escaped(c);
    }
    if (copy) copy->data[n]=0;
    return 1;
}

static byte labels(Symbol *r)
{
    word i,n,used=0;
    r->handle=reply.handle;
    r->count=reply.count;
    r->index=reply.index;
    r->cols=reply.columns;
    for (i=0;i<r->cols;++i) {
        if (get_byte()!='T') return fail("Invalid label");
        n=get_word();
        if (used+n+1>LABELS) return fail("Alias long labels");
        while (n--) r->value[used++]=get_byte();
        r->value[used++]=0;
    }
    if (!online) return fail(diagnostic);
    r->type='R';
    r->error[0]=0;
    return 1;
}

static void columns(Symbol *r)
{
    char *p=r->value;
    word i;
    for (i=0;i<r->cols;++i) {
        if (i) separator();
        print(p);
        p+=strlen(p)+1;
    }
}

static byte local_arg(char *s, char type, char **out)
{
    Symbol *v;
    word n;
    s=trim(s);
    n=strlen(s);
    if (type=='T' && n>=2 && (*s=='"' || *s==39) && *s==s[n-1]) {
        s[n-1]=0;
        *out=s+1;
        return 1;
    }
    if (type=='I' && (isdigit(*s) || *s=='-')) {
        *out=s;
        return 1;
    }
    v=find(s,0);
    if (!v || v->type!=type) return fail("Invalid local argument");
    *out=v->value;
    return 1;
}

static byte selectors(Symbol *r, char *s)
{
    char *p,*label,*end;
    byte i,k=0,found;
    word len;
    if (!r->count) return fail("Empty result");
    do {
        s=trim(s);
        end=s;
        if (*s==39 || *s=='"') {
            end=strchr(s+1,*s);
            if (!end) return fail("Missing quote");
            ++end;
        }
        end=strchr(end,',');
        if (end) *end++=0;
        if (!local_arg(s,'T',&label)) return 0;
        p=r->value;
        found=255;
        for (i=0;i<r->cols;++i) {
            if (EQ(p,label)) {
                if (found!=255) return fail("Ambiguous label. Use AS");
                found=i;
            }
            p+=strlen(p)+1;
        }
        if (found==255) return fail("Unknown column");
        if (k==16) return fail("Too many fields");
        selection[k++]=found;
        s=end;
    } while (s);
    if (assigning && k!=1) return fail("Select one field to copy");
    if (!request('R',r->handle)) return fail(diagnostic);
    for (i=0;i<r->cols;++i) {
        starts[i]=offset++;
        len=get_word();
        if (!online || len>reply.length-offset) return fail(diagnostic);
        offset+=len;
    }
    for (i=0;i<k && !cancelled;++i) {
        if (i) separator();
        offset=starts[selection[i]];
        if (!field(assigning ? &value : NULL)) return 0;
    }
    return 1;
}

static byte object(Symbol *r, char *suffix)
{
    char op=0,*arg;
    long n;
    word len=strlen(suffix);
    if (!current_session()) return fail(diagnostic);
    if (len && suffix[len-1]==']') {
        suffix[len-1]=0;
        if (*suffix=='[') return selectors(r,suffix+1);
        if (strncmp(suffix,".index[",7)) return fail("Use .index[n]");
        if (!local_arg(suffix+7,'I',&arg) || !integer(arg,&n)) return 0;
        if (n<1 || n>r->count) return fail("Index out of range");
        begin_request('J',r->handle);
        append_word((word)n);
        if (!submit()) return fail(diagnostic);
    } else {
        if (EQ(suffix,".count")) return numeric(r->count);
        if (EQ(suffix,".index")) return numeric(r->index);
        if (EQ(suffix,".column_count")) return numeric(r->cols);
        if (EQ(suffix,".errors")) return scalar('T',*r->error?r->error:"none");
        if (EQ(suffix,".columns") && !assigning) { columns(r); return 1; }
        if (EQ(suffix,".drop") && !assigning) {
            if (!request('D',r->handle)) return fail(diagnostic);
            memset(r,0,sizeof(*r));
            print("OK");
            return 1;
        }
        if (EQ(suffix,".first")) op='F';
        if (EQ(suffix,".last")) op='L';
        if (EQ(suffix,".next")) op='N';
        if (EQ(suffix,".previous")) op='B';
        if (!op) return fail("Unknown result operation");
        if (!request(op,r->handle)) return fail(diagnostic);
    }
    r->index=reply.index;
    return numeric(r->index);
}

static byte meta(char *s)
{
    if (EQ(s,".rows_affected")) return scalar(affected.type,affected.data);
    if (EQ(s,".last_insert_id")) return scalar(inserted.type,inserted.data);
    if (EQ(s,".statement")) return scalar('T',sql_text);
    if (EQ(s,".errors")) return scalar('T',*sql_error?sql_error:"none");
    if (EQ(s,".elapsed_ms")) return numeric(elapsed);
    if (EQ(s,".error_code")) return numeric(sql_code);
    if (EQ(s,".success")) return numeric(*sql_text && !*sql_error);
    if (EQ(s,".database")) return scalar('T',database);
    return fail("Unknown sql property");
}

static byte bindings(char *s)
{
    char quote=0,*p;
    char name[NAME+1];
    Symbol *v;
    word mask=0,bit,n;
    while (*s) {
        if (quote) {
            if (*s==quote) quote=0;
            ++s;
        } else if (*s==39 || *s=='"' || *s=='`') quote=*s++;
        else if (*s=='[') { quote=']'; ++s; }
        else if (*s=='-' && s[1]=='-') break;
        else if (*s=='/' && s[1]=='*') {
            p=strstr(s+2,"*/");
            if (!p) break;
            s=p+2;
        } else if (*s++==':') {
            p=s;
            while (isalnum(*s) || *s=='_') ++s;
            n=s-p;
            if (!n || n>NAME) return fail("Invalid parameter");
            memcpy(name,p,n);
            name[n]=0;
            v=find(name,0);
            if (!v || v->type=='R') return fail("Missing parameter");
            bit=1U<<(v-vars);
            if (mask&bit) continue;
            mask|=bit;
            append_byte(n);
            append_bytes(name,n);
            append_byte(v->type);
            n=strlen(v->value);
            append_word(n);
            append_bytes(v->value,n);
        }
    }
    return 1;
}

static byte show_rows(void)
{
    word i,j;
    byte ok=1;
    columns(&temp);
    for (i=0;i<temp.count && !cancelled;++i) {
        newline();
        if (cancelled) break;
        if (!request(i?'N':'R',temp.handle)) { ok=0; break; }
        for (j=0;j<temp.cols && !cancelled;++j) {
            if (j) separator();
            if (!field(NULL)) { ok=0; break; }
        }
        if (!ok) break;
    }
    if (!temp.count) print(" (0 rows)");
    if (online && !request('D',temp.handle)) ok=0;
    if (!ok) return fail(diagnostic);
    return 1;
}

static byte sql(char *s)
{
    word n=strlen(dest);
    strcpy(sql_text,s);
    affected.type=inserted.type='N';
    affected.data[0]=inserted.data[0]=sql_error[0]=0;
    elapsed=sql_code=0;
    begin_request('X',0);
    append_byte(n);
    append_bytes(dest,n);
    append_word(strlen(s));
    append_bytes(s,strlen(s));
    if (!bindings(s)) goto bad;
    if (!submit()) {
        err=diagnostic;
        if (online) {
            elapsed=reply.elapsed;
            sql_code=reply.code?reply.code:reply.error;
        }
        goto bad;
    }
    elapsed=reply.elapsed;
    if (!reply.handle) {
        if (!field(&affected) || !field(&inserted)) goto bad;
        print("OK");
        if (affected.type=='I') {
            print(" - "); print(affected.data); print(EQ(affected.data,"1") ? " row affected" : " rows affected");
        }
        return 1;
    }
    if (!labels(&temp)) goto bad;
    if (!assigning) return show_rows();
    strcpy(temp.name,dest);
    *target=temp;
    print("OK - "); print(decimal(temp.count)); print(" records");
    return 1;
bad:
    if (!sql_code) sql_code=1;
    strcpy(sql_error,err);
    if (assigning && target->type=='R') {
        strncpy(target->error,err,79);
        target->error[79]=0;
    }
    return 0;
}

static byte expression(char *s)
{
    char name[NAME+1],*p=s;
    word n=strlen(s);
    Symbol *v;
    long x;
    byte ok;
    if (n>=2 && (*s=='"' || *s==39) && s[n-1]==*s) {
        s[n-1]=0;
        return scalar('T',s+1);
    }
    if (isdigit(*s) || (*s=='-' && isdigit(s[1]))) {
        if (!integer(s,&x)) return 0;
        return scalar('I',ltoa(x,number,10));
    }
    while (isalnum(*p) || *p=='_') ++p;
    if (p==s || p-s>NAME) return sql(s);
    memcpy(name,s,p-s);
    name[p-s]=0;
    if (EQ(name,"sql") && *p=='.') return meta(p);
    if (*p==' ') return sql(s);
    v=find(name,0);
    if (!v) {
        if (*p=='.' || *p=='[') return fail("Unknown result");
        return sql(s);
    }
    if (v->type=='R') {
        ok=object(v,p);
        if (!ok) {
            strncpy(v->error,err,79);
            v->error[79]=0;
        } else if (!EQ(p,".errors")) v->error[0]=0;
        return ok;
    }
    if (EQ(p,"++") || EQ(p,"--")) {
        if (v->type!='I' || !integer(v->value,&x)) return fail("Integer required");
        if ((*p=='+' && x==LONG_MAX) || (*p=='-' && x==LONG_MIN))
            return fail("Integer overflow");
        ltoa(*p=='+' ? x+1 : x-1,v->value,10);
    } else if (*p) return fail("Invalid scalar operation");
    return scalar(v->type,v->value);
}

static byte reconnect(void)
{
    if (!connect_db()) return fail(diagnostic);
    memset(vars,0,sizeof(vars));
    strcpy(database,"demo");
    sql_text[0]=sql_error[0]=0;
    affected.type=inserted.type='N';
    elapsed=sql_code=0;
    print(reply.caps&2 ? "Books - disposable writes" : "Books - read only");
    return 1;
}

static byte manager(char op, char *name, char *statement)
{
    word i;
    char *answer;
    strcpy(sql_text,statement);
    sql_error[0]=0;
    affected.type=inserted.type='N';
    elapsed=sql_code=0;
    if (op!='H' && !identifier(name)) {
        err="Invalid database name";
        goto bad;
    }
    if (op=='K') {
        print("Drop "); print(name); print("? Type YES");
        newline();
        if (!input()) { err="Cancelled"; goto bad; }
        answer=trim(line);
        if (!EQ(answer,"YES")) { err="Cancelled"; goto bad; }
    }
    begin_request(op,0);
    append_bytes(name,strlen(name));
    if (!submit()) {
        err=diagnostic;
        if (online) { elapsed=reply.elapsed; sql_code=reply.error; }
        goto bad;
    }
    elapsed=reply.elapsed;
    if (op=='U') strcpy(database,name);
    if (op=='H') {
        i=0;
        while (offset<reply.length && !cancelled) {
            if (i++) separator();
            if (!field(NULL)) goto bad;
        }
    } else print("OK");
    return 1;
bad:
    strcpy(sql_error,err);
    if (!sql_code) sql_code=1;
    return 0;
}

static byte run(char *s)
{
    char *p=s;
    byte i;
    word n=strlen(s);
    if (n && s[n-1]==';') { s[n-1]=0; s=trim(s); }
    if (!*s) return 1;
    if (EQ(s,"reconnect")) return reconnect();
    if (EQ(s,"help")) {
        print("r=SELECT * FROM books"); newline();
        print("r.columns r.count r.index[100]"); newline();
        print("r.first .last .next .previous"); newline();
        print("r['title'] r.errors r.drop"); newline();
        print("i=1 i++ variables sql.errors"); newline();
        print("show tables / describe books"); newline();
        print("show databases / use demo"); newline();
        print("reconnect clears the session");
        return 1;
    }
    if (EQ(s,"variables")) {
        if (!current_session()) return fail(diagnostic);
        for (i=0;i<SLOTS;++i) if (vars[i].name[0]) {
            print(vars[i].name); print(" = ");
            if (vars[i].type=='R') {
                print(decimal(vars[i].count)); print(" records");
            } else display(vars[i].type,vars[i].value);
            newline();
        }
        return 1;
    }
    dest="";
    assigning=0;
    while (isalnum(*p) || *p=='_') ++p;
    while (*p==' ') ++p;
    if (*p=='=') {
        *p++=0;
        dest=trim(s);
        if (!identifier(dest) || EQ(dest,"sql") || EQ(dest,"variables") || EQ(dest,"help") || EQ(dest,"reconnect")) return fail("Invalid or reserved name");
        target=find(dest,1);
        if (!target) return fail("Variable table full");
        assigning=1;
        s=trim(p);
        if (!*s) return fail("Missing expression");
    }
    value.type=0;
    if (!assigning) {
        if (!stricmp(s,"show databases")) return manager('H',"",s);
        if (!strnicmp(s,"create database ",16)) return manager('C',trim(s+16),s);
        if (!strnicmp(s,"drop database ",14)) return manager('K',trim(s+14),s);
        if (!strnicmp(s,"use ",4)) return manager('U',trim(s+4),s);
    }
    if (!stricmp(s,"show tables")) {
        i=sql("SELECT name FROM sqlite_schema WHERE type IN ('table','view') ORDER BY name");
        strcpy(sql_text,s);
        return i;
    }
    if (!strnicmp(s,"describe ",9)) {
        p=trim(s+9);
        if (!identifier(p)) return fail("Invalid table name");
        strcpy(schema,"PRAGMA table_info('");
        strcat(schema,p);
        strcat(schema,"')");
        i=sql(schema);
        strcpy(sql_text,s);
        return i;
    }
    if (!expression(s)) return 0;
    if (assigning && value.type) {
        long x;
        if (value.type=='I' && !integer(value.data,&x)) return 0;
        if (target->type=='R' && !request('D',target->handle)) return fail(diagnostic);
        strcpy(target->name,dest);
        target->type=value.type;
        strcpy(target->value,value.data);
        display(value.type,value.data);
    }
    return 1;
}

void main(void)
{
    char *s;
    *(byte *)0x02be=0;
    put(125);
    print("FUJI SQL  /  v1"); newline();
    if (!reconnect()) print(diagnostic);
    newline();
    for (;;) {
        print("$ ");
        if (!input()) { print("Input error"); newline(); continue; }
        strcpy(command,line);
        s=trim(command);
        if (*s=='$') s=trim(s+1);
        lines=width=cancelled=0;
        paging=1;
        if (!run(s)) { print("Error: "); print(err); }
        paging=cancelled=0;
        newline();
    }
}
