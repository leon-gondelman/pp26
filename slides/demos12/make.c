/* A dangling pointer, with the pointer passed through a function of another file (same.c).
   gcc -Wall -Wextra -O2 -c make.c      no warning
   gcc -fanalyzer -c make.c             no warning
   gcc make.c same.c && ./a.out         undefined behavior                                 */
#include <stdio.h>

int *same(int *q);                /* defined in same.c */

int *make(void) {
    int x = 42;
    return same(&x);              /* the address of x leaves the function; x does not */
}

int main(void) {
    int *r = make();
    printf("%d\n", *r);
    return 0;
}
