#include "pch.h"
#include "Core/EngineCore.h"

GEngine& GEngine::Get()
{
    static GEngine instance;
    return instance;
}

GLFWwindow* GEngine::GetMainWindow() const
{
    return _main_window;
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

    glClearColor( 0.2f, 0.3f, 0.3f, 1.0f );
    return InitErrorCode::Success;
}
