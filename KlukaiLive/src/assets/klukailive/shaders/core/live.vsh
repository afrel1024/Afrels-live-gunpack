#version 150

#moj_import <light.glsl>
#moj_import <fog.glsl>

in vec3 Position;
in vec2 UV0;
in vec3 Normal;

uniform mat4 PartPose, ModelViewMat, ProjMat;
uniform mat3 PartNormal, IViewRotMat;
uniform vec2 FrameUV;
uniform ivec4 LightOverlay;
uniform vec4 PartColor;
uniform vec3 Light0_Direction, Light1_Direction;
uniform sampler2D Sampler1, Sampler2;
uniform int FogShape;

// Match the vanilla entity fragment stage. Keep view-space lighting and
// fog independent of the mesh's local pivot, just like the CPU path.
out vec4 vertexColor, lightMapColor, overlayColor, normal;
out float vertexDistance;
out vec2 texCoord0;

void main() {
    vec4 pos = PartPose * vec4(Position, 1.0);
    vec3 n = normalize(PartNormal * Normal);
    gl_Position = ProjMat * ModelViewMat * pos;
    vertexDistance = fog_distance(ModelViewMat, IViewRotMat * pos.xyz, FogShape);
    vertexColor = minecraft_mix_light(Light0_Direction, Light1_Direction, n, PartColor);
    overlayColor = texelFetch(Sampler1, LightOverlay.zw, 0);
    lightMapColor = texelFetch(Sampler2, LightOverlay.xy, 0);
    texCoord0 = UV0 + FrameUV;
    normal = ProjMat * ModelViewMat * vec4(n, 0.0);
}
