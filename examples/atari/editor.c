#include <string.h>
#include "editor.h"

#define ROW (*(volatile byte *)84)
#define COL (*(volatile word *)85)
#define SCREEN (*(byte **)88)
#define OLDCHR (*(byte *)93)
#define OLDADR (*(byte **)94)
#define EOL 155
#define WIDTH 36
extern void __fastcall__ put(byte c);
extern byte readkey(void);

static char history[4096], draft[CAP+1];
static word entries[32], used;
byte history_count;

char *history_at(byte index)
{
    return history+entries[index];
}

void remember(const char *s)
{
    word size=strlen(s)+1, skip;
    byte i;
    if (size==1 || (history_count && !strcmp(history_at(history_count-1),s))) return;
    while (history_count==32 || used+size>sizeof(history)) {
        skip=entries[1];
        used-=skip;
        memmove(history,history+skip,used);
        --history_count;
        for (i=0;i<history_count;++i) entries[i]=entries[i+1]-skip;
    }
    entries[history_count++]=used;
    strcpy(history+used,s);
    used+=size;
}

/* Reserve physical lines through E: so the OS handles bottom scrolling.
   Write only inside the prompt. ATASCII controls never reach the screen. */
static byte top, rows;
static byte *cell(word pos)
{
    return SCREEN+(top+pos/WIDTH)*40+2+pos%WIDTH;
}

static void draw(char *s, word from, word len, word old)
{
    byte *p,c;
    word i;
    while (rows<=(len+2)/WIDTH) {
        put(EOL);
        ++rows;
        top=ROW+1-rows;

    }
    p=cell(0);
    p[0]='$'-32;
    p[1]=0;
    p=cell(from+2);
    for (i=from;i<=len || i<=old;++i) {
        c=i<len?s[i]:' ';
        if (c<96) c-=32;
        *p++=c;
        if ((i+3)%WIDTH==0) p+=4;
    }
    /* E: restores the saved cell before it handles the next output byte. */
    OLDCHR=*OLDADR;
}

byte edit(char *s)
{
    word len=0,pos=0,old,start,saved=0;
    byte key,h=history_count,overflow=0;
    top=ROW;
    rows=1;
    *s=0;
    draw(s,0,0,0);
    for (;;) {
        *cell(pos+2)^=128;
        key=readkey();
        *cell(pos+2)^=128;
        if (key==EOL || key==27) {
            if (key==27) { *s=0; overflow=0; }
            ROW=top+(len+2)/WIDTH;
            COL=2;
            put(EOL);
            return !overflow;
        }
        if (overflow && key!=21) continue;
        old=len;
        start=pos;
        switch (key) {
        case 30: if (pos) --pos; continue;
        case 31: if (pos<len) ++pos; continue;
        case 1: pos=0; continue;
        case 5: pos=len; continue;
        case 21: len=pos=start=overflow=0; *s=0; break;
        case 28:
        case 29:
            if (key==28) {
                if (!h) continue;
                if (h==history_count) { strcpy(draft,s); saved=pos; }
                --h;
            } else {
                if (h==history_count) continue;
                ++h;
            }
            strcpy(s,h==history_count?draft:history_at(h));
            len=strlen(s);
            pos=h==history_count?saved:len;
            start=0;
            break;
        case 126:
            if (!pos) continue;
            start=--pos;
            /* fall through */
        case 156:
        case 254:
            if (pos==len) continue;
            memmove(s+pos,s+pos+1,len-pos);
            --len;
            break;
        default:
            if (key<32 || key>125) continue;
            if (len==CAP) { overflow=1; put(253); continue; }
            memmove(s+pos+1,s+pos,len-pos+1);
            s[pos++]=key;
            ++len;
        }
        draw(s,start,len,old);
    }
}
