#pragma once

#include <cstdint>

class GEngine
{
public:
    enum class InitErrorCode : int8_t
    {
        Fail    = -1,
        Success = 0
    };

    static GEngine& Get();
    GLFWwindow*     GetMainWindow() const;

    InitErrorCode Init( GLint version_major, GLint version_minor, int width, int height,
                        const char* title, GLFWmonitor* monitor, GLFWwindow* share );

private:
    GEngine()  = default;
    ~GEngine() = default;
    GEngine( const GEngine& )            = delete;
    GEngine& operator=( const GEngine& ) = delete;

    GLFWwindow* _main_window = nullptr;
};
