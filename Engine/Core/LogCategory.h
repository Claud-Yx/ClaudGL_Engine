#pragma once
#include <string>
#include <string_view>
#include <format>

#include "Enum/LogLevel.h"

#define DECLARE_LOG_CATEGORY(Name) extern struct FLogCategory log##Name
#define DEFINE_LOG_CATEGORY(Name, DefaultMinLevel) constinit FLogCategory log##Name{"Log"#Name, ELogLevel::##DefaultMinLevel}

DECLARE_LOG_CATEGORY( Default );

struct FLogCategory
{
    FLogCategory() = delete;

    constexpr FLogCategory( std::string_view name, ELogLevel level )
        : _name{ name },
          _default_level{ level }
    {
        _cur_level = _default_level;
    }

    std::string_view GetName() const { return _name; }
    std::string      GetBracketName() const;

    std::string_view _name{};
    ELogLevel        _cur_level{ ELogLevel::Info };
    ELogLevel        _default_level{ ELogLevel::Info };
};
