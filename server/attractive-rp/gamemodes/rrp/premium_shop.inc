/* RUSSIA RP Premium Hub. Included after premium_core.inc.
 * All durable goods live in rrp_premium; no legacy balance/car records are changed.
 * This file is encoded Windows-1251. Catalog bits are stable persistence IDs.
 */
#if defined _rrp_premium_shop_included
    #endinput
#endif
#define _rrp_premium_shop_included

#define RRP_SHOP_MAIN       (32100)
#define RRP_SHOP_VIP        (32101)
#define RRP_SHOP_GARAGE     (32102)
#define RRP_SHOP_WARDROBE   (32103)
#define RRP_SHOP_IDENTITY   (32104)
#define RRP_SHOP_BUNDLES    (32105)
#define RRP_SHOP_PROFILE    (32106)
#define RRP_SHOP_TITLES     (32108)
#define RRP_SHOP_COLORS     (32109)
#define RRP_SHOP_DETAIL     (32120)
#define RRP_SHOP_CONFIRM    (32121)
#define RRP_SHOP_CAR        (32122)
#define RRP_SHOP_SKIN       (32123)
#define RRP_SHOP_TITLE      (32124)
#define RRP_SHOP_COLOR      (32125)
#define RRP_SHOP_HELP       (32126)
#define RRP_SHOP_PASS_PRICE (200)
#define RRP_SHOP_QUOTE_TTL  (60)

#define RRP_SHOP_WHITE      (0xFFFFFFFF)
#define RRP_SHOP_GREEN      (0x8DE0A6FF)
#define RRP_SHOP_RED        (0xFF8A80FF)

enum E_RRP_SHOP_KIND
{
    rskNone,
    rskVip,
    rskCar,
    rskSkin,
    rskTitle,
    rskColor,
    rskBundle,
    rskPass
};
enum E_RRP_SHOP_CAR
{
    rscName[24],
    rscModel,
    rscPrice
};
static const rrpShopCars[][E_RRP_SHOP_CAR] =
{
    {"Sultan",   560, 199},
    {"Elegy",    562, 249},
    {"Super GT", 506, 299},
    {"Infernus", 411, 499},
    {"Turismo",  451, 449},
    {"NRG-500",  522, 299}
};
enum E_RRP_SHOP_SKIN
{
    rssName[32],
    rssModel,
    rssPrice
};
static const rrpShopSkins[][E_RRP_SHOP_SKIN] =
{
    {"Классический костюм", 46,  59},
    {"Городской стиль",     59,  59},
    {"Свободный стиль",    101,  69},
    {"Деловой образ",      120,  79},
    {"Чёрный костюм",      164,  79},
    {"Путешественник",     170,  69},
    {"Спортивный образ",   180,  69},
    {"Вечерний образ",     233,  79}
};
enum E_RRP_SHOP_TITLE
{
    rstName[24],
    rstPrice
};
static const rrpShopTitles[][E_RRP_SHOP_TITLE] =
{
    {"Первопроходец", 39},
    {"Коллекционер",  59},
    {"Путешественник",49},
    {"Меценат",       79},
    {"Легенда",       99},
    {"Дрифтер",       59},
    {"Семьянин",      49},
    {"Медиамагнат",   79}
};
enum E_RRP_SHOP_COLOR
{
    rscoName[24],
    rscoRGBA,
    rscoVehicle,
    rscoPrice
};
static const rrpShopColors[][E_RRP_SHOP_COLOR] =
{
    {"Небесный",  0x74B9FFFF, 79, 39},
    {"Коралловый",0xFF8A80FF,  3, 39},
    {"Золотой",   0xFFD166FF,  6, 59},
    {"Лиловый",   0xC792EAFF,126, 49},
    {"Мятный",    0x7CE0C3FF, 86, 49},
    {"Жемчужный", 0xF5F5F5FF,  1, 39}
};
static const rrpShopVipNames[][] = {"Нет", "Silver", "Gold", "Diamond"};
static const rrpShopVipPrices[] = {0, 149, 399, 799};
static const rrpShopVipCooldown[] = {300, 180, 90, 45};
static const rrpShopBundleNames[][] = {"Первый шаг", "Личный стиль", "Драйвер"};
static const rrpShopBundlePrices[] = {99, 249, 649};

static rrpShopSession[MAX_PLAYERS];
static rrpShopQuoteSession[MAX_PLAYERS];
static rrpShopQuoteAccount[MAX_PLAYERS];
static rrpShopQuoteDeadline[MAX_PLAYERS];
static rrpShopQuoteSeason[MAX_PLAYERS];
static rrpShopQuoteKind[MAX_PLAYERS];
static rrpShopQuoteItem[MAX_PLAYERS];
static rrpShopQuotePrice[MAX_PLAYERS];
static rrpShopQuoteStage[MAX_PLAYERS];
static rrpShopSelected[MAX_PLAYERS];
static rrpShopSelectedAccount[MAX_PLAYERS];
static rrpShopVehicle[MAX_PLAYERS];
static rrpShopVehicleModel[MAX_PLAYERS];
static rrpShopVehicleOwner[MAX_VEHICLES];
static rrpShopVehicleSession[MAX_VEHICLES];
static rrpShopNextSpawn[MAX_PLAYERS];
static Text3D:rrpShopLabel[MAX_PLAYERS];

stock RRPShopBit(index)
{
    if(index < 0 || index >= 30) return 0;
    return (1 << index);
}
stock RRPShopCopy(playerid, desired[E_RRP_PROFILE])
{
    for(new E_RRP_PROFILE:i = E_RRP_PROFILE:0; i < E_RRP_PROFILE; i++) desired[i] = rrpProfile[playerid][i];
    return 1;
}
stock RRPShopMessage(playerid, const message[])
{
    SendClientMessage(playerid, RRP_SHOP_RED, message);
    return 1;
}
stock bool:RRPShopReady(playerid)
{
    if(!RRPReady(playerid))
    {
        RRPShopMessage(playerid, "Премиальный профиль пока недоступен. Повторите после входа в аккаунт.");
        return false;
    }
    return true;
}
stock RRPShopClearQuote(playerid)
{
    rrpShopQuoteStage[playerid] = 0;
    rrpShopQuoteAccount[playerid] = 0;
    rrpShopQuoteSession[playerid] = 0;
    rrpShopQuoteKind[playerid] = _:rskNone;
    rrpShopQuoteItem[playerid] = -1;
    rrpShopQuotePrice[playerid] = 0;
    rrpShopQuoteDeadline[playerid] = 0;
    rrpShopQuoteSeason[playerid] = 0;
    return 1;
}
stock RRPShopVehicleGone(vehicleid)
{
    if(vehicleid <= 0 || vehicleid >= MAX_VEHICLES) return 0;
    new owner = rrpShopVehicleOwner[vehicleid] - 1;
    if(owner >= 0 && owner < MAX_PLAYERS && rrpShopVehicle[owner] == vehicleid
        && rrpShopVehicleSession[vehicleid] == rrpShopSession[owner])
    {
        rrpShopVehicle[owner] = INVALID_VEHICLE_ID;
        rrpShopVehicleModel[owner] = 0;
    }
    rrpShopVehicleOwner[vehicleid] = 0;
    rrpShopVehicleSession[vehicleid] = 0;
    return 1;
}
stock RRPShopDestroyCar(playerid)
{
    new vehicleid = rrpShopVehicle[playerid];
    if(vehicleid > 0 && vehicleid < MAX_VEHICLES
        && rrpShopVehicleOwner[vehicleid] == playerid + 1
        && rrpShopVehicleSession[vehicleid] == rrpShopSession[playerid])
    {
        new bool:destroy = (IsValidVehicle(vehicleid)
            && GetVehicleModel(vehicleid) == rrpShopVehicleModel[playerid]);
        RRPShopVehicleGone(vehicleid);
        if(destroy) DestroyVehicleEx(vehicleid);
    }
    rrpShopVehicle[playerid] = INVALID_VEHICLE_ID;
    rrpShopVehicleModel[playerid] = 0;
    return 1;
}
stock RRPShopReset(playerid)
{
    if(playerid < 0 || playerid >= MAX_PLAYERS) return 0;
    RRPShopDestroyCar(playerid);
    if(IsValidDynamic3DTextLabel(rrpShopLabel[playerid])) DestroyDynamic3DTextLabel(rrpShopLabel[playerid]);
    rrpShopLabel[playerid] = Text3D:INVALID_STREAMER_ID;
    rrpShopSession[playerid]++;
    if(rrpShopSession[playerid] <= 0) rrpShopSession[playerid] = 1;
    RRPShopClearQuote(playerid);
    rrpShopSelected[playerid] = -1;
    rrpShopSelectedAccount[playerid] = 0;
    rrpShopNextSpawn[playerid] = 0;
    return 1;
}
stock RRPShopVehicleDeath(vehicleid)
{
    if(vehicleid <= 0 || vehicleid >= MAX_VEHICLES || !rrpShopVehicleOwner[vehicleid]) return 0;
    new owner = rrpShopVehicleOwner[vehicleid] - 1;
    new bool:current = (owner >= 0 && owner < MAX_PLAYERS
        && rrpShopVehicle[owner] == vehicleid
        && rrpShopVehicleSession[vehicleid] == rrpShopSession[owner]);
    if(current && IsValidVehicle(vehicleid)
        && GetVehicleModel(vehicleid) != rrpShopVehicleModel[owner]) current = false;
    RRPShopVehicleGone(vehicleid);
    if(!current) return 0;
    if(IsValidVehicle(vehicleid)) DestroyVehicleEx(vehicleid);
    if(IsPlayerConnected(owner))
        SendClientMessage(owner, RRP_SHOP_WHITE, "Премиальный транспорт уничтожен. Право владения сохранено; повторный вызов: /pgarage.");
    return 1;
}
stock bool:RRPShopVehicleAllowed(playerid, vehicleid)
{
    if(vehicleid <= 0 || vehicleid >= MAX_VEHICLES || !rrpShopVehicleOwner[vehicleid]) return true;
    new owner = rrpShopVehicleOwner[vehicleid] - 1;
    if(owner < 0 || owner >= MAX_PLAYERS || !IsPlayerConnected(owner)
        || rrpShopVehicle[owner] != vehicleid
        || rrpShopVehicleSession[vehicleid] != rrpShopSession[owner]
        || !IsValidVehicle(vehicleid)
        || GetVehicleModel(vehicleid) != rrpShopVehicleModel[owner])
    {
        RRPShopVehicleGone(vehicleid);
        return true;
    }
    return (owner == playerid);
}
stock bool:RRPShopCanUse(playerid, bool:exterior = false)
{
    if(!RRPReady(playerid) || GetPlayerState(playerid) != PLAYER_STATE_ONFOOT) return false;
    if(PlayerInfo[playerid][pJailed] || PlayerInfo[playerid][pJailTime] > 0
        || PlayerInfo[playerid][pHospital] || PlayerCuffed[playerid] || Tazer[playerid]
        || TeamPain[playerid] || GetPVarInt(playerid, "AntiDeathRace")
        || GetPVarInt(playerid, "race_check")) return false;
    new Float:health;
    GetPlayerHealth(playerid, health);
    if(health <= 0.0) return false;
    if(exterior && (GetPlayerInterior(playerid) != 0 || GetPlayerVirtualWorld(playerid) != 0)) return false;
    return true;
}
stock bool:RRPShopCanDress(playerid)
{
    if(!RRPShopCanUse(playerid)) return false;
    return (!PlayerInfo[playerid][pMember] && !PlayerInfo[playerid][pLeader]
        && !PlayerInfo[playerid][pkOdet]);
}
stock RRPApplyAppearance(playerid)
{
    if(playerid < 0 || playerid >= MAX_PLAYERS) return 0;
    if(IsValidDynamic3DTextLabel(rrpShopLabel[playerid])) DestroyDynamic3DTextLabel(rrpShopLabel[playerid]);
    rrpShopLabel[playerid] = Text3D:INVALID_STREAMER_ID;
    if(!RRPReady(playerid)) return 0;
    new title = rrpProfile[playerid][rpTitle] - 1;
    new color = rrpProfile[playerid][rpColor] - 1;
    if(title < 0 || title >= sizeof(rrpShopTitles)
        || !(rrpProfile[playerid][rpTitles] & RRPShopBit(title))) title = -1;
    if(color < 0 || color >= sizeof(rrpShopColors)
        || !(rrpProfile[playerid][rpColors] & RRPShopBit(color))) color = -1;
    if(title >= 0 || color >= 0)
    {
        new label[48], rgba = RRP_SHOP_WHITE;
        if(title >= 0) format(label, sizeof(label), "%s", rrpShopTitles[title][rstName]);
        else format(label, sizeof(label), "RUSSIA RP");
        if(color >= 0) rgba = rrpShopColors[color][rscoRGBA];
        rrpShopLabel[playerid] = CreateDynamic3DTextLabel(label, rgba, 0.0, 0.0, 0.50, 15.0,
            playerid, INVALID_VEHICLE_ID, 1, -1, -1, -1);
    }
    if(RRPShopCanDress(playerid) && rrpProfile[playerid][rpSkin] > 0)
    {
        for(new i = 0; i < sizeof(rrpShopSkins); i++)
        {
            if(rrpShopSkins[i][rssModel] == rrpProfile[playerid][rpSkin]
                && (rrpProfile[playerid][rpWardrobe] & RRPShopBit(i)))
            {
                SetPlayerSkinEx(playerid, rrpShopSkins[i][rssModel]);
                break;
            }
        }
    }
    new vehicleid = rrpShopVehicle[playerid];
    if(color >= 0 && vehicleid > 0 && vehicleid < MAX_VEHICLES && IsValidVehicle(vehicleid)
        && rrpShopVehicleOwner[vehicleid] == playerid + 1
        && rrpShopVehicleSession[vehicleid] == rrpShopSession[playerid])
        ChangeVehicleColor(vehicleid, rrpShopColors[color][rscoVehicle], rrpShopColors[color][rscoVehicle]);
    return 1;
}
stock RRPShopPrice(playerid, kind, item)
{
    if(!RRPReady(playerid)) return -1;
    switch(kind)
    {
        case rskVip:
        {
            new tier = rrpProfile[playerid][rpVip];
            if(item < 1 || item > 3 || tier < 0 || tier > 3 || item <= tier) return -1;
            return rrpShopVipPrices[item] - rrpShopVipPrices[tier];
        }
        case rskCar:
        {
            if(item < 0 || item >= sizeof(rrpShopCars) || (rrpProfile[playerid][rpGarage] & RRPShopBit(item))) return -1;
            return rrpShopCars[item][rscPrice];
        }
        case rskSkin:
        {
            if(item < 0 || item >= sizeof(rrpShopSkins) || (rrpProfile[playerid][rpWardrobe] & RRPShopBit(item))) return -1;
            return rrpShopSkins[item][rssPrice];
        }
        case rskTitle:
        {
            if(item < 0 || item >= sizeof(rrpShopTitles) || (rrpProfile[playerid][rpTitles] & RRPShopBit(item))) return -1;
            return rrpShopTitles[item][rstPrice];
        }
        case rskColor:
        {
            if(item < 0 || item >= sizeof(rrpShopColors) || (rrpProfile[playerid][rpColors] & RRPShopBit(item))) return -1;
            return rrpShopColors[item][rscoPrice];
        }
        case rskBundle:
        {
            if(item < 0 || item >= sizeof(rrpShopBundlePrices) || (rrpProfile[playerid][rpClaims] & RRPShopBit(item))) return -1;
            return rrpShopBundlePrices[item];
        }
        case rskPass:
        {
            if(item != 0 || (rrpProfile[playerid][rpSeason] == RRPSeason() && rrpProfile[playerid][rpSeasonPass])) return -1;
            return RRP_SHOP_PASS_PRICE;
        }
    }
    return -1;
}
stock RRPShopName(kind, item, name[], size)
{
    switch(kind)
    {
        case rskVip: if(item >= 1 && item <= 3) return format(name, size, "VIP %s", rrpShopVipNames[item]);
        case rskCar: if(item >= 0 && item < sizeof(rrpShopCars)) return format(name, size, "%s", rrpShopCars[item][rscName]);
        case rskSkin: if(item >= 0 && item < sizeof(rrpShopSkins)) return format(name, size, "%s", rrpShopSkins[item][rssName]);
        case rskTitle: if(item >= 0 && item < sizeof(rrpShopTitles)) return format(name, size, "Титул: %s", rrpShopTitles[item][rstName]);
        case rskColor: if(item >= 0 && item < sizeof(rrpShopColors)) return format(name, size, "Цвет: %s", rrpShopColors[item][rscoName]);
        case rskBundle: if(item >= 0 && item < sizeof(rrpShopBundleNames)) return format(name, size, "Набор: %s", rrpShopBundleNames[item]);
        case rskPass: return format(name, size, "Премиальный сезонный пропуск");
    }
    return format(name, size, "Товар");
}
stock RRPShopGrantVip(desired[E_RRP_PROFILE], tier)
{
    if(tier > desired[rpVip]) desired[rpVip] = tier;
    if(desired[rpVip] >= 1)
    {
        desired[rpTitles] |= 1;
        desired[rpColors] |= 1;
    }
    if(desired[rpVip] >= 2)
    {
        desired[rpTitles] |= RRPShopBit(3);
        desired[rpWardrobe] |= 3;
    }
    if(desired[rpVip] >= 3)
    {
        desired[rpTitles] |= 255;
        desired[rpColors] |= 63;
        desired[rpWardrobe] |= 255;
    }
    return 1;
}
stock bool:RRPShopGrant(desired[E_RRP_PROFILE], kind, item)
{
    switch(kind)
    {
        case rskVip: RRPShopGrantVip(desired, item);
        case rskCar: desired[rpGarage] |= RRPShopBit(item);
        case rskSkin: desired[rpWardrobe] |= RRPShopBit(item);
        case rskTitle: desired[rpTitles] |= RRPShopBit(item);
        case rskColor: desired[rpColors] |= RRPShopBit(item);
        case rskBundle:
        {
            desired[rpClaims] |= RRPShopBit(item);
            switch(item)
            {
                case 0:
                {
                    RRPShopGrantVip(desired, 1);
                    desired[rpGarage] |= 1;
                    desired[rpWardrobe] |= 1;
                }
                case 1:
                {
                    desired[rpTitles] |= 15;
                    desired[rpColors] |= 7;
                    desired[rpWardrobe] |= 15;
                }
                case 2:
                {
                    RRPShopGrantVip(desired, 2);
                    desired[rpGarage] |= 7;
                    desired[rpTitles] |= RRPShopBit(5);
                    desired[rpColors] |= RRPShopBit(2);
                }
                default: return false;
            }
        }
        case rskPass:
        {
            RRPCalendarDesired(desired);
            desired[rpSeasonPass] = 1;
        }
        default: return false;
    }
    return true;
}
stock RRPShopReturn(playerid, kind)
{
    switch(kind)
    {
        case rskVip: return RRPShowVip(playerid);
        case rskCar: return RRPShowGarage(playerid);
        case rskSkin: return RRPShowWardrobe(playerid);
        case rskTitle: return RRPShowTitles(playerid);
        case rskColor: return RRPShowColors(playerid);
        case rskBundle: return RRPShowBundles(playerid);
        case rskPass: return RRPShowSeason(playerid);
    }
    return RRPShowShop(playerid);
}
stock RRPShopDetail(playerid, kind, item)
{
    if(!RRPShopReady(playerid)) return 1;
    RRPShopClearQuote(playerid);
    new price = RRPShopPrice(playerid, kind, item);
    if(price < 1) return RRPShopMessage(playerid, "Этот товар уже куплен или больше недоступен. Обновите каталог.");
    rrpShopQuoteSession[playerid] = rrpShopSession[playerid];
    rrpShopQuoteAccount[playerid] = rrpProfile[playerid][rpAccount];
    rrpShopQuoteDeadline[playerid] = gettime() + RRP_SHOP_QUOTE_TTL;
    rrpShopQuoteSeason[playerid] = RRPSeason();
    rrpShopQuoteKind[playerid] = kind;
    rrpShopQuoteItem[playerid] = item;
    rrpShopQuotePrice[playerid] = price;
    rrpShopQuoteStage[playerid] = 1;
    new name[80], detail[768], info[1024];
    RRPShopName(kind, item, name, sizeof(name));
    switch(kind)
    {
        case rskVip:
        {
            format(detail, sizeof(detail), "Постоянный VIP %s.\nВызов личного премиального транспорта: раз в %d сек.\nSilver: небесный цвет и титул Первопроходец.\nGold: дополнительно два образа и титул Меценат.\nDiamond: все образы, титулы и цвета коллекции.\n\nПри повышении оплачивается разница стоимости уровней.",
                rrpShopVipNames[item], rrpShopVipCooldown[item]);
        }
        case rskCar: format(detail, sizeof(detail), "Личный %s, модель %d.\nПостоянное право владения в премиальном гараже.\nМожно вызвать один автомобиль на улице, вне транспорта.\nОбычные личные автомобили сохраняются отдельно.\nПосле уничтожения автомобиль можно вызвать снова.", rrpShopCars[item][rscName], rrpShopCars[item][rscModel]);
        case rskSkin: format(detail, sizeof(detail), "Образ: %s. Модель SA-MP: %d.\nПостоянно доступен в /wardrobe.\nМожно переодеваться в мирное время, без формы организации.\nОбычная одежда персонажа сохраняется.", rrpShopSkins[item][rssName], rrpShopSkins[item][rssModel]);
        case rskTitle: format(detail, sizeof(detail), "Личный титул над персонажем: %s.\nПостоянно доступен в /identity.\nОтображение можно включать и выключать.", rrpShopTitles[item][rstName]);
        case rskColor: format(detail, sizeof(detail), "Цвет: %s.\nОформление личного титула и премиального автомобиля.\nДоступен постоянно; выбор через /identity.", rrpShopColors[item][rscoName]);
        case rskBundle:
        {
            switch(item)
            {
                case 0: format(detail, sizeof(detail), "Набор Первый шаг:\nVIP Silver навсегда\nSultan в премиальном гараже\nКлассический костюм\nТитул Первопроходец и небесный цвет\n\nНабор приобретается один раз на аккаунт.");
                case 1: format(detail, sizeof(detail), "Набор Личный стиль:\nПервые четыре образа гардероба\nПервые четыре титула коллекции\nНебесный, коралловый и золотой цвета\n\nНабор приобретается один раз на аккаунт.");
                case 2: format(detail, sizeof(detail), "Набор Драйвер:\nVIP Gold навсегда\nSultan, Elegy и Super GT\nТитул Дрифтер и золотой цвет\n\nНабор приобретается один раз на аккаунт.");
            }
        }
        case rskPass: format(detail, sizeof(detail), "Премиальная ветка наград текущего сезона.\nПрогресс бесплатной ветки сохраняется.\nНаграды выдаются за достигнутые уровни в /season.\nПропуск действует до смены сезона.");
    }
    format(info, sizeof(info), "{FFD166}%s\n\n{FFFFFF}%s\n\n{8DE0A6}Стоимость: %d R-Coins\n{FFFFFF}Ваш баланс: %d R-Coins", name, detail, price, rrpProfile[playerid][rpWallet]);
    ShowPlayerDialog(playerid, RRP_SHOP_DETAIL, DIALOG_STYLE_MSGBOX, "RUSSIA RP | Каталог", info, "Купить", "Назад");
    return 1;
}
stock bool:RRPShopQuoteValid(playerid, stage)
{
    if(!RRPReady(playerid) || rrpShopQuoteStage[playerid] != stage
        || rrpShopQuoteAccount[playerid] != rrpProfile[playerid][rpAccount]
        || rrpShopQuoteSession[playerid] != rrpShopSession[playerid]
        || gettime() > rrpShopQuoteDeadline[playerid]) return false;
    if(rrpShopQuoteKind[playerid] == _:rskPass && rrpShopQuoteSeason[playerid] != RRPSeason()) return false;
    return (RRPShopPrice(playerid, rrpShopQuoteKind[playerid], rrpShopQuoteItem[playerid]) == rrpShopQuotePrice[playerid]
        && rrpShopQuotePrice[playerid] > 0);
}
stock RRPShopConfirm(playerid)
{
    if(!RRPShopQuoteValid(playerid, 1))
    {
        RRPShopClearQuote(playerid);
        return RRPShopMessage(playerid, "Предложение устарело. Откройте товар заново.");
    }
    new name[80], info[512];
    RRPShopName(rrpShopQuoteKind[playerid], rrpShopQuoteItem[playerid], name, sizeof(name));
    format(info, sizeof(info), "{FFFFFF}Вы приобретаете: {FFD166}%s\n\n{FFFFFF}Стоимость: {8DE0A6}%d R-Coins\n{FFFFFF}Баланс после покупки: %d R-Coins\n\nПодтвердите покупку в течение %d сек.", name, rrpShopQuotePrice[playerid], rrpProfile[playerid][rpWallet] - rrpShopQuotePrice[playerid], rrpShopQuoteDeadline[playerid] - gettime());
    if(rrpProfile[playerid][rpWallet] < rrpShopQuotePrice[playerid])
    {
        RRPShopClearQuote(playerid);
        return RRPShopMessage(playerid, "Недостаточно R-Coins. Пополнение оформляется у администрации проекта.");
    }
    rrpShopQuoteStage[playerid] = 2;
    ShowPlayerDialog(playerid, RRP_SHOP_CONFIRM, DIALOG_STYLE_MSGBOX, "RUSSIA RP | Подтверждение", info, "Подтвердить", "Отмена");
    return 1;
}
stock RRPShopBuy(playerid)
{
    if(!RRPShopQuoteValid(playerid, 2))
    {
        RRPShopClearQuote(playerid);
        return RRPShopMessage(playerid, "Подтверждение устарело. Откройте товар заново.");
    }
    new desired[E_RRP_PROFILE], kind = rrpShopQuoteKind[playerid], item = rrpShopQuoteItem[playerid];
    new price = rrpShopQuotePrice[playerid], name[80], reason[40], message[144];
    RRPShopClearQuote(playerid);
    RRPShopCopy(playerid, desired);
    if(price < 1 || desired[rpWallet] < price) return RRPShopMessage(playerid, "Недостаточно R-Coins для этой покупки.");
    if(!RRPShopGrant(desired, kind, item)) return RRPShopMessage(playerid, "Товар недоступен. Обновите каталог.");
    desired[rpWallet] -= price;
    format(reason, sizeof(reason), "shop:%d:%d", kind, item);
    if(!RRPCommit(playerid, desired, reason)) return RRPShopMessage(playerid, "Покупка не подтверждена. Проверьте профиль и повторите позже.");
    RRPShopName(kind, item, name, sizeof(name));
    format(message, sizeof(message), "Покупка подтверждена: %s. Баланс: %d R-Coins.", name, rrpProfile[playerid][rpWallet]);
    SendClientMessage(playerid, RRP_SHOP_GREEN, message);
    RRPApplyAppearance(playerid);
    return RRPShopReturn(playerid, kind);
}
stock RRPShowShop(playerid)
{
    if(!RRPShopReady(playerid)) return 1;
    RRPShopClearQuote(playerid);
    new caption[96];
    format(caption, sizeof(caption), "RUSSIA RP | Магазин | %d R-Coins", rrpProfile[playerid][rpWallet]);
    ShowPlayerDialog(playerid, RRP_SHOP_MAIN, DIALOG_STYLE_TABLIST_HEADERS, caption,
        "Раздел\tСодержание\nVIP\tSilver / Gold / Diamond\nПремиальный гараж\t6 автомобилей навсегда\nГардероб\t8 образов персонажа\nЛичный стиль\tТитулы и цвета\nГотовые наборы\tПервый шаг / Стиль / Драйвер\nСезон\tБесплатная и премиальная ветки\nЗадания дня\tНаграды за активную игру\nПуть жителя\t6 достижений\nМой профиль\tПокупки и баланс\nПополнение\tОбратиться к администрации", "Выбрать", "Закрыть");
    return 1;
}
stock RRPShowVip(playerid)
{
    if(!RRPShopReady(playerid)) return 1;
    new info[512] = "Уровень\tСтоимость\tВаш статус\n", row[128], price;
    for(new i = 1; i <= 3; i++)
    {
        price = RRPShopPrice(playerid, _:rskVip, i);
        if(price > 0) format(row, sizeof(row), "%s\t%d R-Coins\tПовысить\n", rrpShopVipNames[i], price);
        else format(row, sizeof(row), "%s\t—\t%s\n", rrpShopVipNames[i], (rrpProfile[playerid][rpVip] == i) ? ("Ваш уровень") : ("Включён"));
        strcat(info, row, sizeof(info));
    }
    ShowPlayerDialog(playerid, RRP_SHOP_VIP, DIALOG_STYLE_TABLIST_HEADERS, "RUSSIA RP | Постоянный VIP", info, "Подробнее", "Назад");
    return 1;
}
stock RRPShowGarage(playerid)
{
    if(!RRPShopReady(playerid)) return 1;
    new info[768] = "Автомобиль\tСтоимость\tСтатус\n", row[112];
    for(new i = 0; i < sizeof(rrpShopCars); i++)
    {
        if(rrpProfile[playerid][rpGarage] & RRPShopBit(i)) format(row, sizeof(row), "%s\t—\tВ гараже\n", rrpShopCars[i][rscName]);
        else format(row, sizeof(row), "%s\t%d R-Coins\tКупить\n", rrpShopCars[i][rscName], rrpShopCars[i][rscPrice]);
        strcat(info, row, sizeof(info));
    }
    ShowPlayerDialog(playerid, RRP_SHOP_GARAGE, DIALOG_STYLE_TABLIST_HEADERS, "RUSSIA RP | Премиальный гараж", info, "Выбрать", "Назад");
    return 1;
}
stock RRPShowWardrobe(playerid)
{
    if(!RRPShopReady(playerid)) return 1;
    new info[1024] = "Образ\tСтоимость\tСтатус\n", row[112];
    for(new i = 0; i < sizeof(rrpShopSkins); i++)
    {
        if(rrpProfile[playerid][rpWardrobe] & RRPShopBit(i)) format(row, sizeof(row), "%s\t—\t%s\n", rrpShopSkins[i][rssName], (rrpProfile[playerid][rpSkin] == rrpShopSkins[i][rssModel]) ? ("Надет") : ("В гардеробе"));
        else format(row, sizeof(row), "%s\t%d R-Coins\tКупить\n", rrpShopSkins[i][rssName], rrpShopSkins[i][rssPrice]);
        strcat(info, row, sizeof(info));
    }
    strcat(info, "Обычная одежда\t—\tСнять премиальный образ", sizeof(info));
    ShowPlayerDialog(playerid, RRP_SHOP_WARDROBE, DIALOG_STYLE_TABLIST_HEADERS, "RUSSIA RP | Гардероб", info, "Выбрать", "Назад");
    return 1;
}
stock RRPShowIdentity(playerid)
{
    if(!RRPShopReady(playerid)) return 1;
    ShowPlayerDialog(playerid, RRP_SHOP_IDENTITY, DIALOG_STYLE_LIST, "RUSSIA RP | Личный стиль", "Титулы над персонажем\nЦвет титула и премиального авто", "Выбрать", "Назад");
    return 1;
}
stock RRPShowTitles(playerid)
{
    if(!RRPShopReady(playerid)) return 1;
    new info[1024] = "Титул\tСтоимость\tСтатус\n", row[112];
    for(new i = 0; i < sizeof(rrpShopTitles); i++)
    {
        if(rrpProfile[playerid][rpTitles] & RRPShopBit(i)) format(row, sizeof(row), "%s\t—\t%s\n", rrpShopTitles[i][rstName], (rrpProfile[playerid][rpTitle] == i + 1) ? ("Выбран") : ("Куплен"));
        else format(row, sizeof(row), "%s\t%d R-Coins\tКупить\n", rrpShopTitles[i][rstName], rrpShopTitles[i][rstPrice]);
        strcat(info, row, sizeof(info));
    }
    strcat(info, "Скрыть титул\t—\t", sizeof(info));
    ShowPlayerDialog(playerid, RRP_SHOP_TITLES, DIALOG_STYLE_TABLIST_HEADERS, "RUSSIA RP | Титулы", info, "Выбрать", "Назад");
    return 1;
}
stock RRPShowColors(playerid)
{
    if(!RRPShopReady(playerid)) return 1;
    new info[768] = "Цвет\tСтоимость\tСтатус\n", row[112];
    for(new i = 0; i < sizeof(rrpShopColors); i++)
    {
        if(rrpProfile[playerid][rpColors] & RRPShopBit(i)) format(row, sizeof(row), "%s\t—\t%s\n", rrpShopColors[i][rscoName], (rrpProfile[playerid][rpColor] == i + 1) ? ("Выбран") : ("Куплен"));
        else format(row, sizeof(row), "%s\t%d R-Coins\tКупить\n", rrpShopColors[i][rscoName], rrpShopColors[i][rscoPrice]);
        strcat(info, row, sizeof(info));
    }
    strcat(info, "Обычный цвет\t—\t", sizeof(info));
    ShowPlayerDialog(playerid, RRP_SHOP_COLORS, DIALOG_STYLE_TABLIST_HEADERS, "RUSSIA RP | Цвета", info, "Выбрать", "Назад");
    return 1;
}
stock RRPShowBundles(playerid)
{
    if(!RRPShopReady(playerid)) return 1;
    new info[512] = "Набор\tСтоимость\tСтатус\n", row[112];
    for(new i = 0; i < sizeof(rrpShopBundleNames); i++)
    {
        if(rrpProfile[playerid][rpClaims] & RRPShopBit(i)) format(row, sizeof(row), "%s\t—\tПолучен\n", rrpShopBundleNames[i]);
        else format(row, sizeof(row), "%s\t%d R-Coins\tКупить\n", rrpShopBundleNames[i], rrpShopBundlePrices[i]);
        strcat(info, row, sizeof(info));
    }
    ShowPlayerDialog(playerid, RRP_SHOP_BUNDLES, DIALOG_STYLE_TABLIST_HEADERS, "RUSSIA RP | Готовые наборы", info, "Подробнее", "Назад");
    return 1;
}
stock RRPShopCount(mask, maximum)
{
    new count;
    for(new i = 0; i < maximum; i++) if(mask & RRPShopBit(i)) count++;
    return count;
}
stock RRPShowProfile(playerid)
{
    if(!RRPShopReady(playerid)) return 1;
    new info[768], title[40] = "Скрыт";
    new chosen = rrpProfile[playerid][rpTitle] - 1;
    if(chosen >= 0 && chosen < sizeof(rrpShopTitles) && (rrpProfile[playerid][rpTitles] & RRPShopBit(chosen)))
        format(title, sizeof(title), "%s", rrpShopTitles[chosen][rstName]);
    format(info, sizeof(info), "{FFD166}Премиальный профиль\n\n{FFFFFF}Баланс: {8DE0A6}%d R-Coins\n{FFFFFF}VIP: %s\nАвтомобилей: %d / %d\nОбразов: %d / %d\nТитулов: %d / %d\nЦветов: %d / %d\nВыбранный титул: %s\nАктивных минут: %d\n\n{FFFFFF}/pgarage — транспорт\n/wardrobe — гардероб\n/identity — личный стиль\n/season — сезон\n/daily — задания дня",
        rrpProfile[playerid][rpWallet], rrpShopVipNames[rrpProfile[playerid][rpVip]],
        RRPShopCount(rrpProfile[playerid][rpGarage], sizeof(rrpShopCars)), sizeof(rrpShopCars),
        RRPShopCount(rrpProfile[playerid][rpWardrobe], sizeof(rrpShopSkins)), sizeof(rrpShopSkins),
        RRPShopCount(rrpProfile[playerid][rpTitles], sizeof(rrpShopTitles)), sizeof(rrpShopTitles),
        RRPShopCount(rrpProfile[playerid][rpColors], sizeof(rrpShopColors)), sizeof(rrpShopColors),
        title, rrpProfile[playerid][rpTotalMinutes]);
    ShowPlayerDialog(playerid, RRP_SHOP_PROFILE, DIALOG_STYLE_MSGBOX, "RUSSIA RP | Мой профиль", info, "Назад", "Закрыть");
    return 1;
}
stock RRPShopTopup(playerid)
{
    if(!RRPShopReady(playerid)) return 1;
    new info[384];
    format(info, sizeof(info), "{FFFFFF}Пополнение R-Coins оформляется у администрации проекта.\n\nВаш аккаунт: %s\nНомер аккаунта: %d\nБаланс: %d R-Coins\n\nПосле подтверждённого начисления баланс появится в магазине.", PlayerInfo[playerid][pNames], rrpProfile[playerid][rpAccount], rrpProfile[playerid][rpWallet]);
    ShowPlayerDialog(playerid, RRP_SHOP_HELP, DIALOG_STYLE_MSGBOX, "RUSSIA RP | Пополнение", info, "Назад", "Закрыть");
    return 1;
}
stock RRPShopSelect(playerid, index)
{
    rrpShopSelected[playerid] = index;
    rrpShopSelectedAccount[playerid] = rrpProfile[playerid][rpAccount];
    return 1;
}
stock bool:RRPShopSelectionValid(playerid, maximum)
{
    return (RRPReady(playerid) && rrpShopSelectedAccount[playerid] == rrpProfile[playerid][rpAccount]
        && rrpShopSelected[playerid] >= 0 && rrpShopSelected[playerid] < maximum);
}
stock RRPShopShowOwnedCar(playerid, index)
{
    RRPShopSelect(playerid, index);
    new caption[80];
    format(caption, sizeof(caption), "RUSSIA RP | %s", rrpShopCars[index][rscName]);
    ShowPlayerDialog(playerid, RRP_SHOP_CAR, DIALOG_STYLE_LIST, caption, "Вызвать автомобиль\nУбрать вызванный автомобиль\nВернуться в гараж", "Выбрать", "Назад");
    return 1;
}
stock RRPShopSpawnCar(playerid, index)
{
    if(!RRPShopReady(playerid)) return 1;
    if(index < 0 || index >= sizeof(rrpShopCars) || !(rrpProfile[playerid][rpGarage] & RRPShopBit(index)))
        return RRPShopMessage(playerid, "Этот автомобиль отсутствует в вашем гараже.");
    if(!RRPShopCanUse(playerid, true))
        return RRPShopMessage(playerid, "Вызвать автомобиль можно на улице, пешком, вне наказаний и игровых мероприятий.");
    if(rrpShopNextSpawn[playerid] > gettime())
    {
        new message[128];
        format(message, sizeof(message), "Следующий вызов транспорта через %d сек.", rrpShopNextSpawn[playerid] - gettime());
        return RRPShopMessage(playerid, message);
    }
    new old = rrpShopVehicle[playerid];
    if(old > 0 && old < MAX_VEHICLES && IsValidVehicle(old) && IsVehicleOccupied(old))
        return RRPShopMessage(playerid, "Сначала освободите ранее вызванный автомобиль.");
    new Float:x, Float:y, Float:z, Float:a;
    GetPlayerPos(playerid, x, y, z);
    GetPlayerFacingAngle(playerid, a);
    x += floatsin(-a, degrees) * 6.0;
    y += floatcos(-a, degrees) * 6.0;
    if(floatabs(x) > 2900.0 || floatabs(y) > 2900.0 || z < -20.0 || z > 1000.0)
        return RRPShopMessage(playerid, "Здесь нельзя безопасно разместить транспорт. Перейдите на обычную улицу.");
    for(new v = 1; v < MAX_VEHICLES; v++)
    {
        if(!IsValidVehicle(v) || v == old) continue;
        new Float:vx, Float:vy, Float:vz;
        GetVehiclePos(v, vx, vy, vz);
        if(floatsqroot((vx-x)*(vx-x) + (vy-y)*(vy-y) + (vz-z)*(vz-z)) < 4.0)
            return RRPShopMessage(playerid, "Впереди недостаточно места для автомобиля. Освободите площадку.");
    }
    new color = 1, selected = rrpProfile[playerid][rpColor] - 1;
    if(selected >= 0 && selected < sizeof(rrpShopColors) && (rrpProfile[playerid][rpColors] & RRPShopBit(selected)))
        color = rrpShopColors[selected][rscoVehicle];
    new vehicleid = CreateVehicle(rrpShopCars[index][rscModel], x, y, z + 0.7, a, color, color, -1);
    if(vehicleid <= 0 || vehicleid >= MAX_VEHICLES || vehicleid == INVALID_VEHICLE_ID || !IsValidVehicle(vehicleid))
        return RRPShopMessage(playerid, "Не удалось вызвать автомобиль. Попробуйте позже; право владения сохранено.");
    VEHICLE[vehicleid - 1][v_X] = x;
    VEHICLE[vehicleid - 1][v_Y] = y;
    VEHICLE[vehicleid - 1][v_Z] = z + 0.7;
    VEHICLE[vehicleid - 1][v_A] = a;
    VEHICLE[vehicleid - 1][vMile] = 0.0;
    VEHICLE[vehicleid - 1][vHealth] = 1000.0;
    VEHICLE[vehicleid - 1][vLock] = 0;
    Fuell[vehicleid] = 100.0;
    if(!Iter_Contains(valid_vehicles, vehicleid)) Iter_Add(valid_vehicles, vehicleid);
    RRPShopDestroyCar(playerid);
    rrpShopVehicle[playerid] = vehicleid;
    rrpShopVehicleModel[playerid] = rrpShopCars[index][rscModel];
    rrpShopVehicleOwner[vehicleid] = playerid + 1;
    rrpShopVehicleSession[vehicleid] = rrpShopSession[playerid];
    SetVehicleVirtualWorld(vehicleid, 0);
    LinkVehicleToInterior(vehicleid, 0);
    SetVehicleParamsEx(vehicleid, 1, 0, 0, 0, 0, 0, 0);
    new vip = rrpProfile[playerid][rpVip];
    if(vip < 0 || vip > 3) vip = 0;
    rrpShopNextSpawn[playerid] = gettime() + rrpShopVipCooldown[vip];
    SendClientMessage(playerid, RRP_SHOP_GREEN, "Автомобиль вызван рядом с вами. Убрать его можно через /pgarage.");
    return 1;
}
stock RRPShopPutAway(playerid)
{
    new vehicleid = rrpShopVehicle[playerid];
    if(vehicleid <= 0 || vehicleid >= MAX_VEHICLES || !IsValidVehicle(vehicleid))
        return RRPShopMessage(playerid, "У вас нет вызванного премиального транспорта.");
    if(!RRPShopCanUse(playerid, true) || IsVehicleOccupied(vehicleid))
        return RRPShopMessage(playerid, "Убрать автомобиль можно на улице, пешком, когда в нём нет игроков.");
    RRPShopDestroyCar(playerid);
    SendClientMessage(playerid, RRP_SHOP_WHITE, "Автомобиль убран в премиальный гараж.");
    return 1;
}
stock RRPShopEquip(playerid, kind, index)
{
    if(!RRPShopReady(playerid)) return 1;
    new desired[E_RRP_PROFILE], reason[40];
    RRPShopCopy(playerid, desired);
    switch(kind)
    {
        case rskSkin:
        {
            if(!RRPShopCanDress(playerid))
                return RRPShopMessage(playerid, "Переодеваться можно пешком, без формы организации, костюма и наказаний.");
            if(index < -1 || index >= sizeof(rrpShopSkins)) return 1;
            if(index >= 0 && !(desired[rpWardrobe] & RRPShopBit(index))) return 1;
            desired[rpSkin] = (index < 0) ? (0) : (rrpShopSkins[index][rssModel]);
        }
        case rskTitle:
        {
            if(index < -1 || index >= sizeof(rrpShopTitles)) return 1;
            if(index >= 0 && !(desired[rpTitles] & RRPShopBit(index))) return 1;
            desired[rpTitle] = index + 1;
        }
        case rskColor:
        {
            if(index < -1 || index >= sizeof(rrpShopColors)) return 1;
            if(index >= 0 && !(desired[rpColors] & RRPShopBit(index))) return 1;
            desired[rpColor] = index + 1;
        }
        default: return 1;
    }
    format(reason, sizeof(reason), "equip:%d:%d", kind, index);
    if(!RRPCommit(playerid, desired, reason)) return RRPShopMessage(playerid, "Выбор пока не сохранён. Повторите позже.");
    if(kind == _:rskSkin && index < 0) SetPlayerSkinEx(playerid, PlayerInfo[playerid][pChar]);
    RRPApplyAppearance(playerid);
    SendClientMessage(playerid, RRP_SHOP_GREEN, "Ваш выбор сохранён.");
    return RRPShopReturn(playerid, kind);
}
stock RRPShopPass(playerid)
{
    return RRPShopDetail(playerid, _:rskPass, 0);
}
stock RRPCreditCommand(playerid, const params[])
{
    if(!IsPlayerAdmin(playerid)) return RRPShopMessage(playerid, "Команда доступна оператору сервера после RCON-авторизации.");
    new target, amount, receipt;
    if(sscanf(params, "iii", target, amount, receipt))
        return SendClientMessage(playerid, RRP_SHOP_WHITE, "Использование: /premiumcredit [id игрока] [R-Coins: 1..1000000000] [номер начисления: 1..1000000000]");
    if(target < 0 || target >= MAX_PLAYERS || amount < 1 || amount > 1000000000 || receipt < 1 || receipt > 1000000000)
        return RRPShopMessage(playerid, "Укажите корректные ID, положительную сумму и номер начисления.");
    new result = RRPCredit(playerid, target, amount, receipt), message[144];
    if(result == 1)
    {
        format(message, sizeof(message), "Начислено %d R-Coins игроку ID %d. Номер начисления: %d.", amount, target, receipt);
        SendClientMessage(playerid, RRP_SHOP_GREEN, message);
        if(IsPlayerConnected(target))
        {
            format(message, sizeof(message), "На ваш баланс начислено %d R-Coins. Открыть магазин: /shop.", amount);
            SendClientMessage(target, RRP_SHOP_GREEN, message);
        }
    }
    else if(result == 2) SendClientMessage(playerid, RRP_SHOP_WHITE, "Это начисление уже выполнено. Повторного зачисления нет.");
    return 1;
}
stock bool:RRPShopDialog(playerid, dialogid, response, listitem, inputtext[])
{
    #pragma unused inputtext
    if(dialogid < 32100 || dialogid > 32149) return false;
    if(!RRPShopReady(playerid)) return true;
    switch(dialogid)
    {
        case RRP_SHOP_MAIN:
        {
            if(!response) return true;
            switch(listitem)
            {
                case 0: RRPShowVip(playerid);
                case 1: RRPShowGarage(playerid);
                case 2: RRPShowWardrobe(playerid);
                case 3: RRPShowIdentity(playerid);
                case 4: RRPShowBundles(playerid);
                case 5: RRPShowSeason(playerid);
                case 6: RRPShowDaily(playerid);
                case 7: RRPShowJourney(playerid);
                case 8: RRPShowProfile(playerid);
                case 9: RRPShopTopup(playerid);
            }
        }
        case RRP_SHOP_VIP:
        {
            if(!response) RRPShowShop(playerid);
            else if(listitem >= 0 && listitem < 3) RRPShopDetail(playerid, _:rskVip, listitem + 1);
        }
        case RRP_SHOP_GARAGE:
        {
            if(!response) RRPShowShop(playerid);
            else if(listitem >= 0 && listitem < sizeof(rrpShopCars))
            {
                if(rrpProfile[playerid][rpGarage] & RRPShopBit(listitem)) RRPShopShowOwnedCar(playerid, listitem);
                else RRPShopDetail(playerid, _:rskCar, listitem);
            }
        }
        case RRP_SHOP_WARDROBE:
        {
            if(!response) RRPShowShop(playerid);
            else if(listitem == sizeof(rrpShopSkins)) RRPShopEquip(playerid, _:rskSkin, -1);
            else if(listitem >= 0 && listitem < sizeof(rrpShopSkins))
            {
                if(rrpProfile[playerid][rpWardrobe] & RRPShopBit(listitem))
                {
                    RRPShopSelect(playerid, listitem);
                    new info[256];
                    format(info, sizeof(info), "Образ: %s\nМодель SA-MP: %d\n\nНадеть этот образ?", rrpShopSkins[listitem][rssName], rrpShopSkins[listitem][rssModel]);
                    ShowPlayerDialog(playerid, RRP_SHOP_SKIN, DIALOG_STYLE_MSGBOX, "RUSSIA RP | Гардероб", info, "Надеть", "Назад");
                }
                else RRPShopDetail(playerid, _:rskSkin, listitem);
            }
        }
        case RRP_SHOP_IDENTITY:
        {
            if(!response) RRPShowShop(playerid);
            else if(listitem == 0) RRPShowTitles(playerid);
            else if(listitem == 1) RRPShowColors(playerid);
        }
        case RRP_SHOP_TITLES:
        {
            if(!response) RRPShowIdentity(playerid);
            else if(listitem == sizeof(rrpShopTitles)) RRPShopEquip(playerid, _:rskTitle, -1);
            else if(listitem >= 0 && listitem < sizeof(rrpShopTitles))
            {
                if(rrpProfile[playerid][rpTitles] & RRPShopBit(listitem)) RRPShopEquip(playerid, _:rskTitle, listitem);
                else RRPShopDetail(playerid, _:rskTitle, listitem);
            }
        }
        case RRP_SHOP_COLORS:
        {
            if(!response) RRPShowIdentity(playerid);
            else if(listitem == sizeof(rrpShopColors)) RRPShopEquip(playerid, _:rskColor, -1);
            else if(listitem >= 0 && listitem < sizeof(rrpShopColors))
            {
                if(rrpProfile[playerid][rpColors] & RRPShopBit(listitem)) RRPShopEquip(playerid, _:rskColor, listitem);
                else RRPShopDetail(playerid, _:rskColor, listitem);
            }
        }
        case RRP_SHOP_BUNDLES:
        {
            if(!response) RRPShowShop(playerid);
            else if(listitem >= 0 && listitem < sizeof(rrpShopBundleNames)) RRPShopDetail(playerid, _:rskBundle, listitem);
        }
        case RRP_SHOP_DETAIL:
        {
            if(response) RRPShopConfirm(playerid);
            else
            {
                new kind = rrpShopQuoteKind[playerid];
                RRPShopClearQuote(playerid);
                RRPShopReturn(playerid, kind);
            }
        }
        case RRP_SHOP_CONFIRM:
        {
            if(response) RRPShopBuy(playerid);
            else
            {
                new kind = rrpShopQuoteKind[playerid];
                RRPShopClearQuote(playerid);
                RRPShopReturn(playerid, kind);
            }
        }
        case RRP_SHOP_CAR:
        {
            if(!response) RRPShowGarage(playerid);
            else if(RRPShopSelectionValid(playerid, sizeof(rrpShopCars)))
            {
                if(listitem == 0) RRPShopSpawnCar(playerid, rrpShopSelected[playerid]);
                else if(listitem == 1) RRPShopPutAway(playerid);
                else if(listitem == 2) RRPShowGarage(playerid);
            }
        }
        case RRP_SHOP_SKIN:
        {
            if(!response) RRPShowWardrobe(playerid);
            else if(RRPShopSelectionValid(playerid, sizeof(rrpShopSkins))) RRPShopEquip(playerid, _:rskSkin, rrpShopSelected[playerid]);
        }
        case RRP_SHOP_PROFILE, RRP_SHOP_HELP:
        {
            if(response) RRPShowShop(playerid);
        }
    }
    return true;
}
