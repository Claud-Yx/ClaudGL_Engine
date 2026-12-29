#pragma once
/*
 * 6.2 결정할 것
 * 1. 호출 위치 얻는 법
 *  -> std::source_location
 *  -> 이유: 최대한 최신 cpp 기능을 이용하고 싶어서
 *  
 * 2. 레벨 검사 위치
 *  -> Log() 안
 *  -> 이유: 굳이 매크로에서 할 이유가 있을까 싶다.
 *  
 * 3. flush 시점
 *  -> 콘솔은 줄마다, 파일은 Warning 이상
 *  -> 이유: Trace/Debug 는 줄 마다 나오는게 맞다. 파일은 굳이 그럴 필요 없고 Warning 이상만 나오면 된다.
 *  
 * 4. 카테고리 표현
 *  -> 카테고리 객체
 *  -> 이유: 솔직히 열거형으로 해도 괜찮을 것 같긴 한데, 언리얼에서도 이렇게 한 이유가
 *           있을 것 같다. 나도 만들어보면서 이유를 찾아보려고 한다.
 *           
 * 5. message 타입
 *  -> std::string_view
 *  -> 이유: Log()안에서 string으로 다시 조작할 이유가 없고 읽기 전용으로만 쓰일 것이기 때문.
 *  
 * 6. Init/Shutdown 호출부
 *  -> Client/main.cpp
 *  -> 이유: Engine 보다 먼저 준비하고 나중에 해제되어야 엔진 문제를 로그로 남길 수 있다.
 *  
 * 7. 릴리스 빌드에서의 Trace/Debug
 *  -> 컴파일에서 뺀다.
 *  -> 이유: Trace/Debug는 말 그대로 개발자를 위한 로그이므로 릴리스에선 뺀다.
 */

#include <filesystem>
#include <fstream>
#include <source_location>
#include <string>
#include <string_view>
#include <format>

#include "LogCategory.h"
#include "Enum/LogLevel.h"

struct FLogCategory;

#ifdef _DEBUG
#define LOG_MIN_LEVEL ELogLevel::Trace
#else
#define LOG_MIN_LEVEL ELogLevel::Info
#endif _DEBUG

#define LOG_THIS(Level, Category, Message, ...) do { if constexpr (LOG_MIN_LEVEL <= ELogLevel::##Level) GLogger::Get().Log( ELogLevel::##Level, Category, std::format( Message, __VA_ARGS__ ) ); } while(0)

#define LogDefault(Level, Message, ...) LOG_THIS(Level, logDefault, Message, __VA_ARGS__)

DECLARE_LOG_CATEGORY( Logger );
#define LogLogger(Level, Message, ...) LOG_THIS(Level, logLogger, Message, __VA_ARGS__)

DECLARE_LOG_CATEGORY( Windows );
#define LogWindows(Level, Message, ...) LOG_THIS(Level, logWindows, Message, __VA_ARGS__)

class GLogger
{
public:
    GLogger( GLogger&& )                 = delete;
    GLogger( const GLogger& )            = delete;
    GLogger& operator=( const GLogger& ) = delete;
    ~GLogger();

    static GLogger& Get();

    void Init( std::filesystem::path file_name );
    void Shutdown();

    void Log( ELogLevel            log_level,
              const FLogCategory&  category,
              std::string_view     message,
              std::source_location location = std::source_location::current() );

    void      SetMinLogLevel( ELogLevel log_level );
    ELogLevel GetMinLogLevel() const;

private:
    GLogger() = default;

    std::ofstream         _log_file{};
    std::filesystem::path _log_file_path{};
    ELogLevel             _min_level{ ELogLevel::Trace };
    bool                  _is_color_enabled{};
};
