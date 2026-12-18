#ifndef FUJI_CLIENT_H
#define FUJI_CLIENT_H

typedef unsigned char byte;
typedef unsigned int word;

typedef struct {
    byte version, caps, state, error, nonce[8];
    word id, handle, count, index, columns, length, code, elapsed;
    byte reserved[4];
} Reply;

extern Reply reply;
extern char diagnostic[161];
extern byte online;

byte connect_db(void);
byte current_session(void);
void begin_request(char op, word handle);
void append_bytes(const void *src, word count);
void append_byte(byte b);
void append_word(word w);
byte submit(void);
byte request(char op, word handle);
byte get_byte(void);
word get_word(void);
extern word offset;

#endif
