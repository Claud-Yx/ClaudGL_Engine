#include "pch.h"
#include "Core/Assert.h"

#include "Core/Logger.h"

void ReportAssertFailure( const char* expression, const char* file, int line,
                          const std::string& message )
{
    GLogger& logger = GLogger::Get();
    logger.Log( ELogLevel::Fatal, "Core", file, line,
                std::format( "Assertion failed: {}", expression ) );
    if ( !message.empty() ) logger.Log( ELogLevel::Fatal, "Core", file, line, message );
}
