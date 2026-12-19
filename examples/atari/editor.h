#ifndef FUJI_EDITOR_H
#define FUJI_EDITOR_H
#include "client.h"

#define CAP 384
extern byte history_count;
char *history_at(byte index);
void remember(const char *s);
void keyboard(void);
byte edit(char *line);
#endif
