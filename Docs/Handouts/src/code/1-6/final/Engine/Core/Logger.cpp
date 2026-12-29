#include "pch.h"
#include "Core/Logger.h"

#include <chrono>
#include <ctime>
#include <iostream>

#ifndef NOMINMAX
#define NOMINMAX         // keeps std::min and std::max usable
#endif
#undef APIENTRY         // glad.h defined it, Windows.h defines it again
#include <Windows.h>

namespace
{
    const char* LevelName( ELogLevel level )
    {
        switch ( level )
        {
        case ELogLevel::Trace:   return "Trace";
        case ELogLevel::Debug:   return "Debug";
        case ELogLevel::Info:    return "Info";
        case ELogLevel::Warning: return "Warn";
        case ELogLevel::Error:   return "Error";
        case ELogLevel::Fatal:   return "Fatal";
        }
        return "?";
    }

    const char* LevelColor( ELogLevel level )
    {
        switch ( level )
        {
        case ELogLevel::Trace:   return "\x1b[90m";
        case ELogLevel::Debug:   return "\x1b[36m";
        case ELogLevel::Info:    return "\x1b[32m";
        case ELogLevel::Warning: return "\x1b[33m";
        case ELogLevel::Error:   return "\x1b[31m";
        case ELogLevel::Fatal:   return "\x1b[97;41m";
        }
        return "\x1b[0m";
    }

    std::string CurrentTimeText()
    {
        using namespace std::chrono;
        const auto now = system_clock::now();
        const auto ms  = duration_cast<milliseconds>( now.time_since_epoch() ) % 1000;

        const std::time_t seconds = std::chrono::system_clock::to_time_t( now );
        std::tm           local{};
        localtime_s( &local, &seconds );

        return std::format( "{:02}:{:02}:{:02}.{:03}", local.tm_hour, local.tm_min, local.tm_sec,
                            static_cast<int>( ms.count() ) );
    }

    std::string_view FileNameOnly( std::string_view path )
    {
        const std::size_t slash = path.find_last_of( "/\\" );
        return ( slash == std::string_view::npos ) ? path : path.substr( slash + 1 );
    }

    bool EnableConsoleColor()
    {
        const HANDLE console = GetStdHandle( STD_OUTPUT_HANDLE );
        DWORD        mode    = 0;
        if ( console == INVALID_HANDLE_VALUE || !GetConsoleMode( console, &mode ) ) return false;
        return SetConsoleMode( console, mode | ENABLE_VIRTUAL_TERMINAL_PROCESSING ) != 0;
    }
}

GLogger& GLogger::Get()
{
    static GLogger instance;
    return instance;
}

void GLogger::Init( const char* file_name )
{
    _use_color = EnableConsoleColor();

    _log_file.open( file_name );
    if ( !_log_file.is_open() ) LOG_WARN( "Log", "cannot open {}, console only", file_name );
}

void GLogger::Shutdown()
{
    _log_file.close();
}

void GLogger::SetMinLevel( ELogLevel level )
{
    _min_level = level;
}

ELogLevel GLogger::GetMinLevel() const
{
    return _min_level;
}

void GLogger::Log( ELogLevel log_level, std::string_view category, const char* file, int line,
                   const std::string& message )
{
    if ( log_level < _min_level ) return;

    const std::string text =
        std::format( "[{}] [{:<5}] [{:<5}] {}  ({}:{})", CurrentTimeText(), LevelName( log_level ),
                     category, message, FileNameOnly( file ), line );

    if ( _use_color ) std::cout << LevelColor( log_level ) << text << "\x1b[0m" << std::endl;
    else              std::cout << text << std::endl;

    if ( _log_file.is_open() ) _log_file << text << std::endl;    // std::endl flushes every line
}
