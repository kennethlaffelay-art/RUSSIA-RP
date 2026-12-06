#if defined Regular
    #undef Regular
#endif
#define RegularNew. _regularNew
#if defined this
    #undef this
#endif
#define this. _regularNew 
#include <Pawn.Regex>
new 
    Regex:RegularNew.NickName,
    Regex:RegularNew.EMail,
    Regex:RegularNew.VK,
    Regex:RegularNew.Telegram,
    Regex:RegularNew.Adverts;
stock RegularNew.Init() { 
    this.NickName = Regex_New("^([A-Z]{1}[a-z]{1,10})_(Mc|Mac|0|al_|Al_|)([A-Z]{1}[a-z]{1,10})");
    this.EMail = Regex_New("[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*@(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\\.)+[a-z0-9](?:[a-z0-9-]*[a-z0-9])?");
    this.VK = Regex_New("^[a-z0-9_.]{5,32}");
    this.Telegram= Regex_New("^[a-z0-9_.]{5,32}");
    this.Adverts = Regex_New("([0-9]{1,3})[^[:digit:]^[:cntrl:]]{1,3}([0-9]{1,3})[^[:digit:]^[:cntrl:]]{1,3}([0-9]{1,3})[^[:digit:]^[:cntrl:]]{1,3}([0-9]{1,3})");
    print("[Module Regex: Load] succefly");
}
stock RegularNew.Exit() {
    Regex_Delete(this.NickName);
    Regex_Delete(this.EMail);
    Regex_Delete(this.VK);
    Regex_Delete(this.Telegram);
    Regex_Delete(this.Adverts);
}
stock RegularNew.IsValidRpName(const nickname[]) { 
    return Regex_Check(nickname, this.NickName);
} 
stock RegularNew.IsValidEmail(const mail_email[]) {
    return Regex_Check(mail_email, this.EMail);
}  
stock RegularNew.IsValidURLVK(const url_vk[]) {
    return Regex_Check(url_vk, this.VK);
}  
stock RegularNew.IsValidAdverts(const check_text[]) {
    return Regex_Check(check_text, this.Adverts);
} //((?:(?:25[0-5]|2[0-4]\d|((1\d{2})|([1-9]?\d)))\.){3}(?:25[0-5]|2[0-4]\d|((1\d{2})|([1-9]?\d)))) >> regular IP
// CMD:testregularnick(playerid) {
//     SendMes(playerid, -1, "Result: Mickey_Waerd = %d", RegularNew.IsValidRpName("Mickey_Waerd"));
//     SendMes(playerid, -1, "Result: MickeyWaerd = %d", RegularNew.IsValidRpName("MickeyWaerd"));
//     SendMes(playerid, -1, "Result: №шслун_÷фукв = %d", RegularNew.IsValidRpName("№шслун_÷фукв"));
//     return 1;
// }