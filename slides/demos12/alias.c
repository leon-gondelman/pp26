/* A pointer into an array, and a call that may move the array (grow.c).
   gcc -Wall -Wextra -O2 -c alias.c     no warning
   gcc -fanalyzer -c alias.c            no warning about f
   gcc alias.c grow.c && ./a.out        undefined behavior                */
#include <stdio.h>
#include <stdlib.h>

int *grow(int *v);                /* defined in grow.c */

int main(void) {
    int *v = malloc(3 * sizeof *v);
    v[0] = 42;
    int *f = &v[0];               /* f points into the array                    */
    v = grow(v);                  /* the array may move to a larger block       */
    printf("%d\n", *f);           /* f still points into the old block          */
    free(v);
    return 0;
}
