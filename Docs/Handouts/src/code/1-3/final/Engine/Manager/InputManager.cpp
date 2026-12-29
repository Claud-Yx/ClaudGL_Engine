#include "pch.h"
#include "Manager/InputManager.h"

#include "Core/EngineCore.h"

bool MInputManager::IsValidKey( EKey key )
{
    const int code = static_cast<int>( key );
    return code >= 0 && code < kKeyRangeMax;
}

void MInputManager::cbSetKey( GLFWwindow* window, int key, int, int action, int )
{
    // GLFW reports keys it does not know as GLFW_KEY_UNKNOWN (-1).
    if ( key == GLFW_KEY_UNKNOWN ) return;

    GEngine* engine = static_cast<GEngine*>( glfwGetWindowUserPointer( window ) );
    engine->GetInputManager()->_current_keys[key] = ( action != GLFW_RELEASE );
}

void MInputManager::Update()
{
    _previous_keys = _current_keys;
}

bool MInputManager::IsKeyPressed( EKey key )
{
    if ( !IsValidKey( key ) ) return false;
    const int code = static_cast<int>( key );
    return _current_keys[code] && !_previous_keys[code];
}

bool MInputManager::IsKeyHeld( EKey key )
{
    if ( !IsValidKey( key ) ) return false;
    const int code = static_cast<int>( key );
    return _current_keys[code] && _previous_keys[code];
}

bool MInputManager::IsKeyReleased( EKey key )
{
    if ( !IsValidKey( key ) ) return false;
    const int code = static_cast<int>( key );
    return !_current_keys[code] && _previous_keys[code];
}
