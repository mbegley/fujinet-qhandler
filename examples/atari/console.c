#include <ctype.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include "editor.h"

#define SLOTS 16
#define LOCAL 96
#define NAME 16
#define LABELS 256
#define EOL 155
#define EQ(a,b) (strcmp((a),(b))==0)
typedef struct {
    char name[NAME+1], type, token;
    word handle, count, index, cols;
    char value[LABELS], error[80];
} Symbol;
typedef struct { char type, data[LOCAL+1]; } Scalar;

char line[126];
extern byte input(void);
extern void __fastcall__ put(byte c);
static Symbol vars[SLOTS], temp;
static Scalar value, affected, inserted;
static char sql_text[CAP+1], sql_error[161], command[CAP+1], number[16];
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

/* Skip doubled delimiters and backslash escapes inside a console literal. */
static char *quoted_end(char *s)
{
    char quote=*s++;
    while (*s) {
        if (*s=='\\' && (s[1]==quote || s[1]=='\\')) s+=2;
        else if (*s!=quote) ++s;
        else if (s[1]==quote) s+=2;
        else return s+1;
    }
    return NULL;
}

static char *unquote(char *s)
{
    char quote=*s++,*out=s,*start=s;
    while (*s) {
        if (*s==quote && !s[1]) break;
        if ((*s=='\\' && (s[1]==quote || s[1]=='\\')) || (*s==quote && s[1]==quote)) ++s;
        *out++=*s++;
    }
    *out=0;
    return start;
}

static byte local_arg(char *s, char type, char **out)
{
    Symbol *v;
    word n;
    s=trim(s);
    n=strlen(s);
    if (type=='T' && n>=2 && (*s=='"' || *s==39) && *s==s[n-1]) {
        if (quoted_end(s)!=s+n) return fail("Invalid string");
        *out=unquote(s);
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

static byte remote(Symbol *v)
{
    return v->type=='R' || v->type=='P';
}

/* At most sixteen bindings. Count aliases directly to avoid a second table. */
static byte shared(Symbol *r)
{
    Symbol *v;
    for (v=vars;v<vars+SLOTS;++v)
        if (v!=r && remote(v) && v->handle==r->handle) return 1;
    return 0;
}

static byte release(Symbol *v)
{
    if (remote(v) && !shared(v) && !request('D',v->handle)) return fail(diagnostic);
    return 1;
}

/* Reuse only an unshared destination so replacement stays atomic at quota. */
static char token(void)
{
    char c;
    Symbol *v;
    if (remote(target) && !shared(target)) return target->token;
    for (c='A';; ++c) {
        for (v=vars;v<vars+SLOTS;++v)
            if (remote(v) && v->token==c) break;
        if (v==vars+SLOTS) return c;
    }
}

static byte fetch_at(Symbol *r, word position)
{
    begin_request('G',r->handle);
    append_word(position);
    return submit();
}

static byte fetch(Symbol *r)
{
    if (r->type=='R') return request('R',r->handle);
    return fetch_at(r,r->index);
}

static byte edit_values(Symbol *r, char op, word pos, byte count, char *s)
{
    byte i,type;
    char *end,*data;
    Symbol *v;
    if (!(reply.caps&16)) return fail("Update firmware for edits");
    if (!op) pos=r->index;
    if (op=='F') pos=1;
    if (op=='L') pos=r->count;
    if (op=='N') pos=r->index+1;
    if (op=='B') pos=r->index-1;
    if (!pos || pos>r->count) return fail("Index out of range");
    begin_request('W',r->handle);
    append_word(pos);
    append_byte(op!=0);
    for (i=0;i<count;++i) {
        if (!s || !*s) return fail("Missing value");
        s=trim(s);
        end=s;
        if (*s==39 || *s=='"') {
            end=quoted_end(s);
            if (!end) return fail("Missing quote");
            while (*end==' ') ++end;
            if (*end && *end!=',') return fail("Expected comma");
        }
        end=strchr(end,',');
        if (end) *end++=0;
        data=trim(s);
        if (*data==39 || *data=='"') {
            type='T';
            data=unquote(data);
        } else if (!stricmp(data,"null")) {
            type='N';
            data="";
        } else if (isdigit(*data) || *data=='-' || *data=='.') {
            type=strpbrk(data,".eE")?'F':'I';
        } else {
            v=find(data,0);
            if (!*data || !v || remote(v)) return fail("Invalid edit value");
            type=v->type;
            data=v->value;
        }
        append_byte(selection[i]);
        append_byte(type);
        append_word(strlen(data));
        append_bytes(data,strlen(data));
        s=end;
    }
    if (s) return fail("Too many values");
    if (!submit()) return fail(diagnostic);
    r->index=op?reply.index:r->index;
    print("Edited "); print(decimal(pos));
    return 1;
}

static byte save_rows(Symbol *r, byte all)
{
    word n;
    if (!(reply.caps&16)) return fail("Update firmware for saves");
    if (!all && !r->index) return fail("Empty result");
    begin_request('V',r->handle);
    append_word(all?0:r->index);
    if (!submit()) return fail(diagnostic);
    n=get_word();
    if (!online) return fail(diagnostic);
    print("Saved "); print(decimal(n));
    return 1;
}

static byte selectors(Symbol *r, char *s, char op, word pos, char *rhs)
{
    char *p,*label,*end;
    byte i,k=0,found;
    word len;
    if (!r->count) return fail("Empty result");
    while (s) {
        s=trim(s);
        end=s;
        if (*s==39 || *s=='"') {
            end=quoted_end(s);
            if (!end) return fail("Missing quote");
        }
        end=strchr(end,',');
        if (end) *end++=0;
        if (*s==':') {
            label=trim(s+1);
            if (!*label) return fail("Missing column");
        } else if (!local_arg(s,'T',&label)) return 0;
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
    }
    if (rhs) return edit_values(r,op,pos,k,rhs);
    if (assigning && k>1) return fail("Select one field to copy");
    if (assigning && !k && !(reply.caps&8)) return fail("Update firmware for records");
    if (op) {
        begin_request(op,r->handle);
        if (op=='J') append_word(pos);
        if (!submit()) return fail(diagnostic);
        r->index=reply.index;
    }
    if (!k && assigning) {
        if (target->handle!=r->handle && !release(target)) return 0;
        if (target!=r) *target=*r;
        strcpy(target->name,dest);
        target->type='P';
        target->error[0]=0;
        print("Record "); print(decimal(target->index));
        return 1;
    }
    if (!op && !fetch(r)) return fail(diagnostic);
    if (!k) {
        for (i=0;i<r->cols && !cancelled;++i) {
            if (i) separator();
            if (!field(NULL)) return 0;
        }
        return 1;
    }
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

static byte show_rows(Symbol *r)
{
    word i,j;
    byte ok=1;
    if (r!=&temp && !(reply.caps&8)) return fail("Update firmware for .all");
    columns(r);
    for (i=0;i<r->count && !cancelled;++i) {
        newline();
        if (cancelled) break;
        if (r==&temp) ok=request(i?'N':'R',r->handle);
        else ok=fetch_at(r,i+1);
        if (!ok) break;
        for (j=0;j<r->cols && !cancelled;++j) {
            if (j) separator();
            if (!field(NULL)) { ok=0; break; }
        }
        if (!ok) break;
    }
    if (!r->count) print(" (0 rows)");
    if (r==&temp && online && !request('D',r->handle)) ok=0;
    if (!ok) return fail(diagnostic);
    return 1;
}

static byte object(Symbol *r, char *suffix)
{
    char op=0,*arg,*fields=NULL,*end,*rhs=NULL;
    long n=0;
    if (!current_session()) return fail(diagnostic);
    if (EQ(suffix,".index")) return numeric(r->index);
    if (EQ(suffix,".errors")) return scalar('T',*r->error?r->error:"none");
    if (EQ(suffix,".columns") && !assigning) { columns(r); return 1; }
    if (EQ(suffix,".drop") && !assigning) {
        if (!release(r)) return 0;
        memset(r,0,sizeof(*r));
        print("OK");
        return 1;
    }
    if (!assigning && EQ(suffix,".save")) return save_rows(r,0);
    if (!assigning && EQ(suffix,".save_all")) return save_rows(r,1);
    if (r->type=='P' && *suffix && *suffix!='[') return fail("Fixed record");
    if (!assigning && EQ(suffix,".all")) return show_rows(r);
    if (EQ(suffix,".count")) return numeric(r->count);
    if (EQ(suffix,".column_count")) return numeric(r->cols);
    if (!strncmp(suffix,".index[",7)) {
        end=strchr(suffix+7,']');
        if (!end) return fail("Use .index[n]");
        *end=0;
        if (!local_arg(suffix+7,'I',&arg) || !integer(arg,&n)) return 0;
        if (n<1 || n>r->count) return fail("Index out of range");
        op='J';
        suffix=end+1;
    }
    fields=strchr(suffix,'[');
    if (fields) {
        end=fields+1;
        while (*end && *end!=']') {
            if (*end==39 || *end=='"') {
                end=quoted_end(end);
                if (!end) return fail("Missing quote");
            } else ++end;
        }
        if (!*end) return fail("Missing ]");
        *end++=0;
        end=trim(end);
        if (*end) {
            if (*end!='=' || assigning) return fail("Invalid assignment");
            rhs=trim(end+1);
        }
        *fields++=0;
    }
    if (op && *suffix) return fail("Invalid selector");
    if (EQ(suffix,".first")) op='F';
    else if (EQ(suffix,".last")) op='L';
    else if (EQ(suffix,".next")) op='N';
    else if (EQ(suffix,".previous")) op='B';
    else if (*suffix && !EQ(suffix,".current")) return fail("Unknown result operation");
    return selectors(r,fields,op,(word)n,rhs);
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
            if (!v || remote(v)) return fail("Missing parameter");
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

static byte sql(char *s)
{
    char key=assigning ? token() : 0;
    strcpy(sql_text,s);
    affected.type=inserted.type='N';
    affected.data[0]=inserted.data[0]=sql_error[0]=0;
    elapsed=sql_code=0;
    begin_request('X',0);
    append_byte(assigning);
    if (assigning) append_byte(key);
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
    if (!assigning) return show_rows(&temp);
    temp.token=key;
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
        if (quoted_end(s)!=s+n) return fail("Invalid string");
        return scalar('T',unquote(s));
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
    if (remote(v)) {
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
    if (EQ(s,"history")) {
        for (i=0;i<history_count && !cancelled;++i) {
            print(history_at(i)); newline();
        }
        return 1;
    }
    if (EQ(s,"help")) {
        print("history / Up Down / Ctrl-A E U"); newline();
        print("b=r.first b.index r.current"); newline();
        print("r=SELECT * FROM books"); newline();
        print("r.all r.columns r.count r.index[100]"); newline();
        print("r.first .last .next .previous"); newline();
        print("r[:title]='New' r.save r.save_all"); newline();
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
            } else if (vars[i].type=='P') {
                print("Record "); print(decimal(vars[i].index));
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
        if (!identifier(dest) || EQ(dest,"sql") || EQ(dest,"variables") || EQ(dest,"help") || EQ(dest,"history") || EQ(dest,"reconnect")) return fail("Invalid or reserved name");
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
        if (!release(target)) return 0;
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
    *(byte *)752=1;
    *(byte *)82=2;
    keyboard();
    /* ANTIC 2 uses COLOR1 luminance and COLOR2 hue for text. */
    *(byte *)709=0x0c;
    *(byte *)710=0x20;
    *(byte *)712=0;
    put(125);
    print("FUJI SQL  /  v1"); newline();
    if (!reconnect()) print(diagnostic);
    newline();
    for (;;) {
        if (!edit(command)) { print("Input too long"); newline(); continue; }
        s=trim(command);
        if (*s) remember(s);
        lines=width=cancelled=0;
        paging=1;
        if (!run(s)) { print("Error: "); print(err); }
        paging=cancelled=0;
        newline();
    }
}
