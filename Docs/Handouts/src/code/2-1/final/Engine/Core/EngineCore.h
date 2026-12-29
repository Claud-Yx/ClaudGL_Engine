#pragma once

#include <cstdint>
#include <functional>
#include <memory>

class MInputManager;

class GEngine
{
public:
    enum class InitErrorCode : int8_t
    {
        GLADFailed   = -3,
        WindowFailed = -2,
        GLFWFailed   = -1,
        Success      = 0
    };

    static GEngine& Get();
    GLFWwindow*     GetMainWindow() const;
    MInputManager*  GetInputManager() const;

    [[nodiscard]] InitErrorCode Init( GLint version_major, GLint version_minor, int width, int height,
                                      const char* title, GLFWmonitor* monitor, GLFWwindow* share );
    void Run();
    void RequestQuit();
    void Shutdown();

    void SetUpdateCallback( std::function<void( float )> func );
    void SetFramebufferSizeCallback( GLFWframebuffersizefun func );

private:
    GEngine()  = default;
    ~GEngine() = default;
    GEngine( const GEngine& )            = delete;
    GEngine& operator=( const GEngine& ) = delete;

    void Update( float delta_time );

    GLFWwindow*                    _main_window = nullptr;
    std::unique_ptr<MInputManager> _input_manager;
    std::function<void( float )>   _on_update;

    bool   _is_glfw_ready = false;
    bool   _is_running    = true;
    double _last_frame_time{};
    double _delta_time{};
};
