#pragma once
#include <string>
#include <string_view>
#include <format>

enum class ELogLevel
{
    Trace,
    Debug,
    Info,
    Warning,
    Error,
    Fatal
};

namespace NLogLevel
{
    inline std::string ToString( ELogLevel log_level, std::string brackets = {} )
    {
        std::string level{};
        switch ( log_level )
        {
        case ELogLevel::Trace: level = "Trace";
            break;
        case ELogLevel::Debug: level = "Debug";
            break;
        case ELogLevel::Info: level = "Info";
            break;
        case ELogLevel::Warning: level = "Warning";
            break;
        case ELogLevel::Error: level = "Error";
            break;
        case ELogLevel::Fatal: level = "Fatal";
            break;
        default: level = "Unknown";
        }

        if ( brackets.size() >= 2 )
        {
            level = brackets[0] + level + brackets[1];
        }

        return level;
    }

    inline std::string GetLevelColorCode( ELogLevel log_level )
    {
        std::string color_code{};
        switch ( log_level )
        {
        case ELogLevel::Trace: color_code = "90";
            break;
        case ELogLevel::Debug: color_code = "36";
            break;
        case ELogLevel::Info: color_code = "37";
            break;
        case ELogLevel::Warning: color_code = "33";
            break;
        case ELogLevel::Error: color_code = "31";
            break;
        case ELogLevel::Fatal: color_code = "97;41";
            break;
        default: color_code = "30;100";
        }

        return color_code;
    }
}
