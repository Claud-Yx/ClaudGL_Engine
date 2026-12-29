#include "pch.h"

#include <cstdlib>

#include "Core/EngineCore.h"
#include "Core/FileSystem.h"
#include "Core/Logger.h"
#include "Manager/InputManager.h"

namespace
{
    const char* GLDebugSourceName( GLenum source )
    {
        switch ( source )
        {
        case GL_DEBUG_SOURCE_API:             return "API";
        case GL_DEBUG_SOURCE_WINDOW_SYSTEM:   return "Window system";
        case GL_DEBUG_SOURCE_SHADER_COMPILER: return "Shader compiler";
        case GL_DEBUG_SOURCE_THIRD_PARTY:     return "Third party";
        case GL_DEBUG_SOURCE_APPLICATION:     return "Application";
        case GL_DEBUG_SOURCE_OTHER:           return "Other";
        }
        return "?";
    }

    const char* GLDebugTypeName( GLenum type )
    {
        switch ( type )
        {
        case GL_DEBUG_TYPE_ERROR:               return "Error";
        case GL_DEBUG_TYPE_DEPRECATED_BEHAVIOR: return "Deprecated";
        case GL_DEBUG_TYPE_UNDEFINED_BEHAVIOR:  return "Undefined";
        case GL_DEBUG_TYPE_PORTABILITY:         return "Portability";
        case GL_DEBUG_TYPE_PERFORMANCE:         return "Performance";
        case GL_DEBUG_TYPE_MARKER:              return "Marker";
        case GL_DEBUG_TYPE_PUSH_GROUP:          return "Push group";
        case GL_DEBUG_TYPE_POP_GROUP:           return "Pop group";
        case GL_DEBUG_TYPE_OTHER:               return "Other";
        }
        return "?";
    }

    const char* GLDebugSeverityName( GLenum severity )
    {
        switch ( severity )
        {
        case GL_DEBUG_SEVERITY_HIGH:         return "High";
        case GL_DEBUG_SEVERITY_MEDIUM:       return "Medium";
        case GL_DEBUG_SEVERITY_LOW:          return "Low";
        case GL_DEBUG_SEVERITY_NOTIFICATION: return "Notification";
        }
        return "?";
    }

    // Looks at the severity only.
    ELogLevel GLDebugLogLevel( GLenum severity )
    {
        switch ( severity )
        {
        case GL_DEBUG_SEVERITY_HIGH:         return ELogLevel::Error;
        case GL_DEBUG_SEVERITY_MEDIUM:       return ELogLevel::Warning;
        case GL_DEBUG_SEVERITY_LOW:          return ELogLevel::Info;
        case GL_DEBUG_SEVERITY_NOTIFICATION: return ELogLevel::Trace;   // hidden: main sets Debug
        }
        return ELogLevel::Warning;
    }

    void APIENTRY cbGLDebugMessage( GLenum source, GLenum type, GLuint id, GLenum severity,
                                    GLsizei, const GLchar* message, const void* )
    {
        GLogger::Get().Log( GLDebugLogLevel( severity ), "GL", __FILE__, __LINE__,
                            std::format( "{} / {} / {} / #{}: {}", GLDebugSourceName( source ),
                                         GLDebugTypeName( type ), GLDebugSeverityName( severity ),
                                         id, message ) );
    }

    const char* GLText( GLenum name )
    {
        const GLubyte* text = glGetString( name );
        return text ? reinterpret_cast<const char*>( text ) : "(none)";
    }

    void LogDriverInfo()
    {
        LOG_INFO( "GL", "Vendor: {}", GLText( GL_VENDOR ) );
        LOG_INFO( "GL", "Renderer: {}", GLText( GL_RENDERER ) );
        LOG_INFO( "GL", "Version: {}", GLText( GL_VERSION ) );
        LOG_INFO( "GL", "GLSL: {}", GLText( GL_SHADING_LANGUAGE_VERSION ) );
    }

    void EnableDebugOutput()
    {
        GLint flags = 0;
        glGetIntegerv( GL_CONTEXT_FLAGS, &flags );
        const bool is_debug = ( flags & GL_CONTEXT_FLAG_DEBUG_BIT ) != 0;

        glEnable( GL_DEBUG_OUTPUT );
        glEnable( GL_DEBUG_OUTPUT_SYNCHRONOUS );
        glDebugMessageCallback( cbGLDebugMessage, nullptr );

        LOG_INFO( "GL", "Debug context: {}, synchronous output: {}", is_debug ? "yes" : "no",
                  glIsEnabled( GL_DEBUG_OUTPUT_SYNCHRONOUS ) ? "on" : "off" );
    }
}

void cbFramebufferSize( GLFWwindow*, int width, int height )
{
    glViewport( 0, 0, width, height );
}

void cbUpdate( float )
{
    GEngine&       engine = GEngine::Get();
    MInputManager* input  = engine.GetInputManager();

    if ( input->IsKeyPressed( EKey::A ) ) glClearColor( 0.5f, 0.2f, 0.2f, 1.0f );
    if ( input->IsKeyPressed( EKey::S ) ) glClearColor( 0.2f, 0.5f, 0.2f, 1.0f );
    if ( input->IsKeyPressed( EKey::D ) ) glClearColor( 0.2f, 0.2f, 0.5f, 1.0f );
    if ( input->IsKeyPressed( EKey::Escape ) ) engine.RequestQuit();
}

int main()
{
    GLogger::Get().Init( "ClaudGL.log" );
    GLogger::Get().SetMinLevel( ELogLevel::Debug );     // Trace shows the GL notifications too

    if ( !FileSystem::Init() )
    {
        GLogger::Get().Shutdown();
        return EXIT_FAILURE;        // the reason is in the log already
    }
    LOG_INFO( "File", "asset root: {}", FileSystem::GetAssetRoot().generic_string() );

    GEngine&   engine = GEngine::Get();
    const auto result = engine.Init( 4, 6, 800, 600, "ClaudGL Engine", nullptr, nullptr );
    if ( result != GEngine::InitErrorCode::Success )
    {
        LOG_ERROR( "Core", "engine init failed at stage {}", static_cast<int>( result ) );
        GLogger::Get().Shutdown();
        return EXIT_FAILURE;
    }

    LogDriverInfo();
    EnableDebugOutput();

    engine.SetFramebufferSizeCallback( cbFramebufferSize );
    engine.SetUpdateCallback( cbUpdate );
    engine.Run();

    engine.Shutdown();
    GLogger::Get().Shutdown();
    return EXIT_SUCCESS;
}
