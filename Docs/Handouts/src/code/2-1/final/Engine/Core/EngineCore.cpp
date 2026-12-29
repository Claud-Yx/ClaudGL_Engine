#include "pch.h"
#include "Core/EngineCore.h"

#include <utility>

#include "Core/Assert.h"
#include "Core/Logger.h"
#include "Manager/InputManager.h"

namespace
{
    void cbGLFWError( int error_code, const char* description )
    {
        LOG_ERROR( "GLFW", "{:#010x}: {}", error_code, description );
    }
}

GEngine& GEngine::Get()
{
    static GEngine instance;
    return instance;
}

GLFWwindow* GEngine::GetMainWindow() const
{
    return _main_window;
}

MInputManager* GEngine::GetInputManager() const
{
    ASSERT_MSG( _input_manager != nullptr, "GetInputManager() needs a successful Init()" );
    return _input_manager.get();
}

GEngine::InitErrorCode GEngine::Init( GLint version_major, GLint version_minor, int width, int height,
                                      const char* title, GLFWmonitor* monitor, GLFWwindow* share )
{
    glfwSetErrorCallback( cbGLFWError );

    if ( !glfwInit() ) return InitErrorCode::GLFWFailed;
    _is_glfw_ready = true;

    glfwWindowHint( GLFW_CONTEXT_VERSION_MAJOR, version_major );
    glfwWindowHint( GLFW_CONTEXT_VERSION_MINOR, version_minor );
    glfwWindowHint( GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE );
#ifndef NDEBUG
    glfwWindowHint( GLFW_CONTEXT_DEBUG, GLFW_TRUE );    // must come before glfwCreateWindow
#endif

    _main_window = glfwCreateWindow( width, height, title, monitor, share );
    if ( !_main_window )
    {
        Shutdown();
        return InitErrorCode::WindowFailed;
    }

    glfwMakeContextCurrent( _main_window );
    if ( !gladLoadGLLoader( reinterpret_cast<GLADloadproc>( glfwGetProcAddress ) ) )
    {
        LOG_ERROR( "Core", "GLAD could not load the OpenGL functions" );
        Shutdown();
        return InitErrorCode::GLADFailed;
    }

    _input_manager = std::make_unique<MInputManager>();
    glfwSetWindowUserPointer( _main_window, this );
    glfwSetKeyCallback( _main_window, MInputManager::cbSetKey );

    glClearColor( 0.2f, 0.3f, 0.3f, 1.0f );
    _is_running = true;
    LOG_INFO( "Core", "Engine initialized: {}x{}", width, height );
    return InitErrorCode::Success;
}

void GEngine::Run()
{
    ASSERT_MSG( _main_window != nullptr, "Run() needs a successful Init()" );
    if ( !_on_update ) LOG_WARN( "Core", "Run() without an update callback" );

    _last_frame_time = glfwGetTime();      // so the first delta covers one frame, not the start-up
    while ( _is_running && !glfwWindowShouldClose( _main_window ) )
    {
        const double now = glfwGetTime();
        _delta_time      = now - _last_frame_time;
        _last_frame_time = now;

        glfwPollEvents();
        glClear( GL_COLOR_BUFFER_BIT );
        Update( static_cast<float>( _delta_time ) );
        _input_manager->Update();
        glfwSwapBuffers( _main_window );
    }
}

void GEngine::RequestQuit()
{
    _is_running = false;
}

void GEngine::Shutdown()
{
    if ( _main_window )
    {
        glfwDestroyWindow( _main_window );      // no key callback can arrive after this line
        _main_window = nullptr;
    }
    _input_manager.reset();

    if ( _is_glfw_ready )
    {
        glfwTerminate();
        _is_glfw_ready = false;
    }
}

void GEngine::SetUpdateCallback( std::function<void( float )> func )
{
    _on_update = std::move( func );
}

void GEngine::SetFramebufferSizeCallback( GLFWframebuffersizefun func )
{
    ASSERT_MSG( _main_window != nullptr, "SetFramebufferSizeCallback() needs a successful Init()" );
    glfwSetFramebufferSizeCallback( _main_window, func );
}

void GEngine::Update( float delta_time )
{
    if ( _on_update ) _on_update( delta_time );
}
