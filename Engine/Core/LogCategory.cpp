#include "pch.h"
#include "LogCategory.h"

#include <format>

DEFINE_LOG_CATEGORY( Default, Trace );

std::string FLogCategory::GetBracketName() const
{
    return std::format( "[{:}]", _name );
}
