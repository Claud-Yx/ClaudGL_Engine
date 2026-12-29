#include "pch.h"
#include "Core/EngineCore.h"

#include <iostream>
#include <utility>

#include "Manager/InputManager.h"

GEngine& GEngine::Get()
{
    static GEngine instance;
    return instance;
}

GLFWwindow* GEngine::GetMainWindow() const
{
    return _main_window;
}

MInputManager* GEngine::GetInputManager()
{
    return _input_manager.get();
}

GEngine::InitErrorCode GEngine::Init( GLint version_major, GLint version_minor, int width, int height,
                                      const char* title, GLFWmonitor* monitor, GLFWwindow* share )
{
    glfwInit();
    glfwWindowHint( GLFW_CONTEXT_VERSION_MAJOR, version_major );
    glfwWindowHint( GLFW_CONTEXT_VERSION_MINOR, version_minor );
    glfwWindowHint( GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE );

    _main_window = glfwCreateWindow( width, height, title, monitor, share );
    glfwMakeContextCurrent( _main_window );
    if ( !gladLoadGLLoader( reinterpret_cast<GLADloadproc>( glfwGetProcAddress ) ) )
    {
        return InitErrorCode::Fail;
    }

    _input_manager = std::make_unique<MInputManager>();
    glfwSetWindowUserPointer( _main_window, this );
    glfwSetKeyCallback( _main_window, MInputManager::cbSetKey );

    glClearColor( 0.2f, 0.3f, 0.3f, 1.0f );
    return InitErrorCode::Success;
}

void GEngine::Run()
{
    if ( !_on_update ) std::cout << "Run() without an update callback\n";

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

void GEngine::SetUpdateCallback( std::function<void( float )> func )
{
    _on_update = std::move( func );
}

void GEngine::SetFramebufferSizeCallback( GLFWframebuffersizefun func )
{
    glfwSetFramebufferSizeCallback( _main_window, func );
}

void GEngine::Update( float delta_time )
{
    if ( _on_update ) _on_update( delta_time );
}
