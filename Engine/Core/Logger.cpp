#include "pch.h"
#include "Logger.h"
#include <chrono>
#include <filesystem>
#include <iostream>
#include <Windows.h>

#include "LogCategory.h"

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
    SetConsoleOutputCP( CP_UTF8 );
    
    // Set file path

    // -- time
    auto                    sec = std::chrono::floor<std::chrono::milliseconds>( std::chrono::system_clock::now() );
    std::chrono::zoned_time ztime{ std::chrono::current_zone(), sec };

    _log_file_path = std::filesystem::current_path();
    _log_file_path.append( file_name.string() + std::format( "_{:%F_%H-%M-%S}.log", ztime ) );

    _log_file.open( _log_file_path.string(), std::ios::out );
    if ( not _log_file.is_open() )
    {
        std::cout << "Log file is not opened. path: " << _log_file_path.string() << std::endl;
    }

    // Set window console mode
    HANDLE hOutput{};
    hOutput = GetStdHandle( STD_OUTPUT_HANDLE );
    if ( hOutput != INVALID_HANDLE_VALUE )
    {
        DWORD console_mode{};
        if ( GetConsoleMode( hOutput, &console_mode ) )
        {
            SetConsoleMode( hOutput, console_mode | ENABLE_VIRTUAL_TERMINAL_PROCESSING );
        }
    }
}

void GLogger::Shutdown()
{
    if ( _log_file.is_open() )
    {
        std::cout << "Log file saved: " << _log_file_path << '\n'; // <filesystem>
        _log_file << std::flush;
        _log_file.close();
    }
}

void GLogger::Log( ELogLevel log_level, const FLogCategory& category, std::string_view message, std::source_location location )
{
    // check min level
    if ( log_level < _min_level || log_level < category.cur_level ) return;

    // time
    auto                    sec = std::chrono::floor<std::chrono::milliseconds>( std::chrono::system_clock::now() );
    std::chrono::zoned_time ztime{ std::chrono::current_zone(), sec };

    // level
    std::string level{ NLogLevel::ToString( log_level ) };

    // category
    auto category_name = category.GetName();

    // location
    std::filesystem::path path{ location.file_name() };

    // format
    auto log = std::format( "[{:%F %T}] [{:<8}] {}: {} ({}:{})",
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
    _min_level = log_level;
}

ELogLevel GLogger::GetMinLogLevel() const
{
    return _min_level;
}
