/* The function that frees, in its own file. */
#include <stdlib.h>

void consume(int *p) { free(p); }
