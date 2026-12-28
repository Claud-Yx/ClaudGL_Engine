#pragma once
#include <utility>

#include "Enum/LogLevel.h"

extern struct FLogCategory log_default;

struct FLogCategory
{
    FLogCategory() = delete;

    constexpr FLogCategory( std::string_view name, ELogLevel level )
        : name{ name },
          default_level{ level }
    {
        cur_level = default_level;
    }

    std::string_view GetName() const { return name; }

    std::string_view name{};
    ELogLevel        cur_level{ ELogLevel::Info };
    ELogLevel        default_level{ ELogLevel::Info };
};
