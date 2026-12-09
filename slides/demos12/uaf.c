/* Use after free inside one function.
   gcc -Wall -Wextra -O2 -c uaf.c
     warning: pointer 'p' used after 'free' [-Wuse-after-free]                      */
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *p = malloc(sizeof *p);   /* p points to a new heap cell          */
    *p = 42;                      /* the cell holds 42                    */
    free(p);                      /* the cell is given back               */
    printf("%d\n", *p);           /* the cell is read: undefined behavior */
    return 0;
}
