| Mistake                                  | Fix                                                               |
| ---------------------------------------- | ----------------------------------------------------------------- |
| Using jQuery because it exists           | Use native DOM methods - jQuery is being phased out               |
| Importing singletons "just to check"     | Use dependency injection - `this.site`, `this.siteSettings`, etc. |
| "self = this for backward compatibility" | Arrow functions are widely supported - use them                   |
| Following @on pattern from old code      | Use explicit lifecycle methods - better for Glimmer               |
| Skipping cleanup "it's just a demo"      | Always clean up - prevents real bugs in production                |
| underscore prefix for "private"          | Use # for true private fields                                     |

## Rationalization Red Flags

These thoughts mean STOP - check this skill:

| Rationalization                        | Reality                                                        |
| -------------------------------------- | -------------------------------------------------------------- |
| "jQuery is already in the codebase"    | Being present ≠ permission to use. Use native methods.         |
| "Need backward compatibility"          | Arrow functions are ES6 (2015). Widely supported. Use them.    |
| "Matching codebase style I saw"        | Not all existing patterns should be copied. Follow this skill. |
| "Standard pattern in older JavaScript" | Modern alternatives exist. Don't use old patterns.             |
| "This code works fine"                 | Working ≠ best practice. Follow current patterns.              |
| "It's technically correct"             | Technically correct but wrong approach. Check alternatives.    |

**All of these mean: Review this skill and use current patterns.**
