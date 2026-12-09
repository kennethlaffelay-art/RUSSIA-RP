#pragma once
#include <GLES2/gl2.h>
#include <cstdint>
namespace rrp::materials {
using LinkProgramFn=void (*)(GLuint);
enum class LinkResult : uint8_t { Improved, Unknown, NoContext, Uncompiled, PendingDelete, CurrentProgram, VaryingBudget, CompilerUnavailable, CloneCompileFailed, CloneLinkFailed, Exception, PrecisionUnavailable };
// Always invokes original link before returning. No program is made current;
// original shader objects/sources and final attachments remain untouched.
LinkResult linkWithMaterialCandidate(GLuint program,LinkProgramFn original) noexcept;
struct SuccessfulMaterialLinks { uint64_t matte{},prelit{},car{},secondary{}; };
// Cumulative successful link events, not draw calls or live program counts.
SuccessfulMaterialLinks successfulMaterialLinks() noexcept;
}
