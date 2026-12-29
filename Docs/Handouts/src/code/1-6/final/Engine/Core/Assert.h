#pragma once

#include <format>
#include <string>

// Reports through the logger. The break stays in the macro, so the debugger stops on the caller's line.
void ReportAssertFailure( const char* expression, const char* file, int line,
                          const std::string& message = {} );

#ifdef NDEBUG

#define ASSERT( cond )          ( (void)0 )
#define ASSERT_MSG( cond, ... ) ( (void)0 )
#define VERIFY( cond )          ( (void)( cond ) )

#else

#define ASSERT( cond )                                                                      \
    do {                                                                                    \
        if ( !( cond ) ) {                                                                  \
            ReportAssertFailure( #cond, __FILE__, __LINE__ );                               \
            __debugbreak();                                                                 \
        }                                                                                   \
    } while ( 0 )

#define ASSERT_MSG( cond, ... )                                                             \
    do {                                                                                    \
        if ( !( cond ) ) {                                                                  \
            ReportAssertFailure( #cond, __FILE__, __LINE__, std::format( __VA_ARGS__ ) );   \
            __debugbreak();                                                                 \
        }                                                                                   \
    } while ( 0 )

#define VERIFY( cond ) ASSERT( cond )

#endif
