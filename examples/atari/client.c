#include <atari.h>
#include <string.h>
#include "client.h"

Reply reply;
char diagnostic[161];
byte online;
word offset;
static byte frame[512], page[256], nonce[8], loaded;
static word size, serial;
extern void siov(void);

static byte transfer(char op, word aux, void *buf, word count)
{
    byte tries = 2;
    do {
        OS.dcb.ddevic = 0x79;
        OS.dcb.dunit = 1;
        OS.dcb.dcomnd = op;
        OS.dcb.dstats = (op == 'Q' || op == 'A') ? 128 : 64;
        OS.dcb.dbuf = buf;
        OS.dcb.dtimlo = 3;
        OS.dcb.dunuse = 0;
        OS.dcb.dbyt = count;
        OS.dcb.daux = aux;
        siov();
        if (OS.dcb.dstats == 1) return 1;
    } while (--tries);
    return 0;
}

static byte lost(void)
{
    online = 0;
    strcpy(diagnostic, "Outcome unknown. Use reconnect");
    return 0;
}

static byte inspect(void)
{
    return transfer('I', 0, &reply, 32) && reply.version == 1 && (reply.caps & 1);
}

byte current_session(void)
{
    if (!online || !inspect() || memcmp(nonce,reply.nonce,8) || serial!=reply.id)
        return lost();
    return 1;
}

void append_bytes(const void *src, word count)
{
    if (size > sizeof(frame) || count > sizeof(frame)-size) {
        size = 513;
        return;
    }
    memcpy(frame+size, src, count);
    size += count;
}

void append_byte(byte b) { append_bytes(&b,1); }
void append_word(word w) { append_bytes(&w,2); }

void begin_request(char op, word handle)
{
    size = 0;
    append_bytes(nonce, 8);
    append_word(serial+1);
    append_byte(op);
    append_word(handle);
}

byte get_byte(void)
{
    byte n = offset >> 8;
    if (!online || offset >= reply.length) {
        lost();
        return 0;
    }
    if (loaded != n) {
        if (!transfer('P', n, page, sizeof(page)) || !current_session()) return lost();
        loaded = n;
    }
    return page[(byte)offset++];
}

word get_word(void)
{
    byte low = get_byte();
    return low + ((word)get_byte() << 8);
}

byte submit(void)
{
    word polls = 300;
    byte i;
    offset = 0;
    loaded = 255;
    if (!online) {
        strcpy(diagnostic,"Offline. Use reconnect");
        return 0;
    }
    if (size > 512) {
        strcpy(diagnostic, "Request exceeds 512 bytes");
        return 0;
    }
    if (!transfer('Q',size,frame,size)) return lost();
    ++serial;
    do {
        if (!inspect()) return lost();
        if (frame[10]=='Z' && !reply.state && memcmp(reply.nonce,nonce,8)) {
            memcpy(nonce,reply.nonce,8);
            serial = 0;
            return 1;
        }
        if (memcmp(nonce,reply.nonce,8) || reply.id != serial) return lost();
        if (reply.state == 2) return 1;
        if (reply.state == 3) {
            for (i=0; i<reply.length && i<160; ++i) {
                byte c = get_byte();
                if (!online) return 0;
                if (c<32 || c>126) c=63;
                diagnostic[i] = c;
            }
            diagnostic[i]=0;
            return 0;
        }
        if (*(volatile byte *)0x02fc == 28 && frame[10]!='Z') {
            *(volatile byte *)0x02fc=255;
            if (!transfer('A',10,frame,10)) return lost();
        }
    } while (--polls);
    return lost();
}

byte request(char op, word handle)
{
    begin_request(op,handle);
    return submit();
}

byte connect_db(void)
{
    word polls=300;
    online=0;
    do {
        if (!inspect()) {
            strcpy(diagnostic,"No console on $79");
            return 0;
        }
    } while (reply.state==1 && --polls);
    if (!polls) return lost();
    memcpy(nonce, reply.nonce, 8);
    serial=reply.id;
    online=1;
    return request('Z',0);
}
