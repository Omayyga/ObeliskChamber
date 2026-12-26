#pragma once
#include <cstdint>
#include <string>
#include <vector>
namespace nxrt::games::ObeliskChamber {
void randomizer_install();
constexpr const char* kQuitMid = "MID_ObeliskChamber_Quit_Confirm";
void msg_install();
bool msg_ready();
void msg_names_install();
struct TitleText {
    const char *label, *text;
};
void installTitles(const std::vector<TitleText>& titles);
}  // namespace nxrt::games::ObeliskChamber
