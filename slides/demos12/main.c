/* The same use after free, with the free behind a function of another file (consume.c).
   gcc -Wall -Wextra -O2 -c main.c      no warning
   gcc -fanalyzer -c main.c             no use-after-free warning
   gcc main.c consume.c && ./a.out      undefined behavior                              */
#include <stdio.h>
#include <stdlib.h>

void consume(int *p);             /* defined in consume.c */

int main(void) {
    int *p = malloc(sizeof *p);
    *p = 42;
    consume(p);                   /* does consume keep p, free p, or only read it? */
    printf("%d\n", *p);
    return 0;
}
