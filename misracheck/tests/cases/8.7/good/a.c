static int only_here;
int shared;
void fa(void) { only_here = 1; shared = only_here; }
