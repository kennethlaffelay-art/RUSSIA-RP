#include "../moscow33/place_hints.hpp"
#include <cassert>
int main() {
    auto render=[](const std::string &input) {
        std::string result;
        return place_hints::filterLabel(input,[]{return false;},result)?result:input;
    };
    assert(render("Прокат\n{FFFFFF}Подойдите ближе, чтобы войти\n{B6CED9}[ID 734]")=="Прокат\n{B6CED9}[ID 734]");
    assert(render("Подойди сюда, что бы войти\n{B6CED9}[ID 800]").empty());
    assert(render("« Лифт »\nПодойдите ближе\nдля взаимодействия\n[ID 42]")=="« Лифт »\n[ID 42]");
    assert(render("Склад №3\n{FF0000}[Подойдите для взаимодействия]\nЦена: 120")=="Склад №3\nЦена: 120");
    assert(render("24/7\nВладелец: Иван\nИспользуйте /buybiz\nЦена: 120\n[ID 12]")=="24/7\nВладелец: Иван\nЦена: 120\n[ID 12]");
    assert(render("Подойдите к врачу для лечения\n[ID 8]")=="Подойдите к врачу для лечения\n[ID 8]");
    assert(render("Нажмите гудок для входа\n[ID 5]")=="Нажмите гудок для входа\n[ID 5]");
    assert(render("X\n\xcf\xee\xe4\xee\xe9\xe4\xe8\xf2\xe5 \xea\xee \xe2\xf5\xee\xe4\xf3\n[ID 7]")=="X\n[ID 7]");
}
