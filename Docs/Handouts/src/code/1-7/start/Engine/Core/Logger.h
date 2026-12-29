#pragma once

#include <format>
#include <fstream>
#include <string>
#include <string_view>

#include "Enum/LogLevel.h"

class GLogger
{
public:
    static GLogger& Get();

    void Init( const char* file_name );
    void Shutdown();

    void      SetMinLevel( ELogLevel level );
    ELogLevel GetMinLevel() const;

    void Log( ELogLevel log_level, std::string_view category, const char* file, int line,
              const std::string& message );

private:
    GLogger()  = default;
    ~GLogger() = default;
    GLogger( const GLogger& )            = delete;
    GLogger& operator=( const GLogger& ) = delete;

    std::ofstream _log_file{};
    ELogLevel     _min_level{ ELogLevel::Trace };
    bool          _use_color{ false };
};

#define LOG_MESSAGE( level, category, ... ) \
    GLogger::Get().Log( level, category, __FILE__, __LINE__, std::format( __VA_ARGS__ ) )

#define LOG_TRACE( category, ... ) LOG_MESSAGE( ELogLevel::Trace, category, __VA_ARGS__ )
#define LOG_DEBUG( category, ... ) LOG_MESSAGE( ELogLevel::Debug, category, __VA_ARGS__ )
#define LOG_INFO( category, ... )  LOG_MESSAGE( ELogLevel::Info, category, __VA_ARGS__ )
#define LOG_WARN( category, ... )  LOG_MESSAGE( ELogLevel::Warning, category, __VA_ARGS__ )
#define LOG_ERROR( category, ... ) LOG_MESSAGE( ELogLevel::Error, category, __VA_ARGS__ )
#define LOG_FATAL( category, ... ) LOG_MESSAGE( ELogLevel::Fatal, category, __VA_ARGS__ )
