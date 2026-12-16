/* A correct program: two calls that only read the cell, then the free.
   gcc reads.c show.c && ./a.out        prints 42 twice
   With ownership alone, the first call would take the cell from p.                     */
#include <stdio.h>
#include <stdlib.h>

void show(int *p);                /* defined in show.c */

int main(void) {
    int *p = malloc(sizeof *p);
    *p = 42;
    show(p);
    show(p);
    free(p);
    return 0;
}
