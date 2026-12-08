#pragma once
#include <string>
namespace rrp::materials {
bool install() noexcept;
void disable() noexcept;
std::string statsJSON();
}
