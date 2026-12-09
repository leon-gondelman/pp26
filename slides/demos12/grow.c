/* The function that enlarges the array, in its own file. */
#include <stdlib.h>

int *grow(int *v) { return realloc(v, 1000 * sizeof *v); }
