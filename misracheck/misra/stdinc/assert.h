/* misracheck: minimal C99 <assert.h> used only for analysis */
#undef assert
#ifdef NDEBUG
#define assert(ignore) ((void)0)
#else
void __mc_assert(int expression);
#define assert(expression) __mc_assert((expression) ? 1 : 0)
#endif
