/* The same program with realloc called directly: does gcc warn? */
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *v = malloc(3 * sizeof *v);
    v[0] = 42;
    int *f = &v[0];
    v = realloc(v, 1000 * sizeof *v);
    printf("%d\n", *f);
    free(v);
    return 0;
}
