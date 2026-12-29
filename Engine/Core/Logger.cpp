#include "pch.h"
#include "Logger.h"
#include <chrono>
#include <filesystem>
#include <iostream>
#include <Windows.h>

namespace
{
    // Turns on ANSI color codes and UTF-8 output for the console.
    // Returns false when stdout is not a console (for example, redirected to a file).
    bool EnableConsoleColor()
    {
        const HANDLE output = GetStdHandle( STD_OUTPUT_HANDLE );
        if ( output == INVALID_HANDLE_VALUE || output == nullptr ) return false;

        DWORD mode{};
        if ( not GetConsoleMode( output, &mode ) ) return false;

        if ( not(mode & ENABLE_VIRTUAL_TERMINAL_PROCESSING) )
        {
            if ( not SetConsoleMode( output, mode | ENABLE_VIRTUAL_TERMINAL_PROCESSING ) ) return false;
        }

        SetConsoleOutputCP( CP_UTF8 );
        return true;
    }
}

#include "LogCategory.h"

DEFINE_LOG_CATEGORY( Logger, Info );
DEFINE_LOG_CATEGORY( Windows, Info );

GLogger::~GLogger()
{
    Shutdown();
}

GLogger& GLogger::Get()
{
    static GLogger logger;
    return logger;
}

void GLogger::Init( std::filesystem::path file_name )
{
    _is_color_enabled = EnableConsoleColor();

    // Set file path

    // -- time
    auto                    sec = std::chrono::floor<std::chrono::milliseconds>( std::chrono::system_clock::now() );
    std::chrono::zoned_time ztime{ std::chrono::current_zone(), sec };

    _log_file_path = std::filesystem::current_path();
    _log_file_path.append( file_name.string() + std::format( "_{:%F_%H-%M-%S}.log", ztime ) );
    _log_file.open( _log_file_path.string(), std::ios::out );

    if ( not _log_file.is_open() )
        LogLogger( Warning, "Log file is not opened. \n\tpath: {}", _log_file_path.string() );

    else
        LogLogger( Info, "Log file is successfully opened. \n\tpath: {}", _log_file_path.string() );

    if ( _is_color_enabled )
        LogLogger( Info, "Console color is enabled" );
    else
        LogLogger( Warning, "Console color is disabled: the output is not a console" );
}

void GLogger::Shutdown()
{
    if ( _log_file.is_open() )
    {
        LogLogger( Info, "Log file saved: \n\t{}", _log_file_path.string() );
        _log_file << std::flush;
        _log_file.close();
    }
}

void GLogger::Log( ELogLevel log_level, const FLogCategory& category, std::string_view message, std::source_location location )
{
    // check min level
    if ( log_level < _min_level || log_level < category._cur_level ) return;

    // time
    auto                    sec = std::chrono::floor<std::chrono::milliseconds>( std::chrono::system_clock::now() );
    std::chrono::zoned_time ztime{ std::chrono::current_zone(), sec };

    // level
    std::string level{ NLogLevel::ToString( log_level, "[]" ) };

    // category
    auto category_name = category.GetName();

    // location
    std::filesystem::path path{ location.file_name() };

    // format
    auto log = std::format( "[{:%F %T}] {:} {}: {} ({}:{})",
                            ztime, level, category_name, message, path.filename().string(), location.line() );

    std::string color_code{ "\x1b[" };
    color_code.append( NLogLevel::GetLevelColorCode( log_level ) );
    color_code.append( "m" );

    // Console
    std::cout << color_code << log << "\x1b[0m" << std::endl;

    // File
    _log_file << log;

    if ( log_level >= ELogLevel::Warning ) _log_file << std::endl;
    else _log_file << "\n";
}

void GLogger::SetMinLogLevel( ELogLevel log_level )
{
    LogLogger( Info, "Min log level is changed: \n\t{} -> {}", NLogLevel::ToString( _min_level ), NLogLevel::ToString( log_level ) );
    _min_level = log_level;
}

ELogLevel GLogger::GetMinLogLevel() const
{
    return _min_level;
}
