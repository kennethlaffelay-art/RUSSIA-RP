-- Schema only; import into a NEW development database. No donor users or payments.
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS `accounts` (
  `pID` int(11) NOT NULL AUTO_INCREMENT,
  `password` varchar(65) NOT NULL,
  `salt` varchar(11) NOT NULL,
  `Name` varchar(64) NOT NULL,
  `pLevel` int(11) NOT NULL DEFAULT '0',
  `pPhousekey` int(11) NOT NULL DEFAULT '255',
  `pAlcoInvenxua` int(11) NOT NULL DEFAULT '0',
  `pFuelcar` float NOT NULL DEFAULT '0',
  `pHeadValue` int(11) NOT NULL DEFAULT '0',
  `pCar` int(11) NOT NULL DEFAULT '462',
  `pCar2` int(11) NOT NULL DEFAULT '462',
  `pHelper` int(11) NOT NULL DEFAULT '0',
  `pYoutube` int(11) NOT NULL DEFAULT '0',
  `pDonatemoney2` int(11) NOT NULL DEFAULT '0',
  `pDonateRank` int(11) NOT NULL DEFAULT '0',
  `pSex` int(11) NOT NULL DEFAULT '0',
  `pMuted` int(11) NOT NULL DEFAULT '0',
  `pExp` int(11) NOT NULL DEFAULT '0',
  `pCash` int(11) NOT NULL DEFAULT '0',
  `pKills` int(11) NOT NULL DEFAULT '0',
  `pJailed` int(11) NOT NULL DEFAULT '0',
  `pJailTime` int(11) NOT NULL DEFAULT '0',
  `pMats` int(11) NOT NULL DEFAULT '0',
  `pHeal` int(11) NOT NULL DEFAULT '0',
  `pLeader` int(11) NOT NULL DEFAULT '0',
  `pMember` int(11) NOT NULL DEFAULT '0',
  `pRank` int(11) NOT NULL DEFAULT '0',
  `pJob` int(11) NOT NULL DEFAULT '0',
  `pVodPrava` int(11) NOT NULL DEFAULT '0',
  `pBizLic` int(11) NOT NULL DEFAULT '0',
  `pFlyLic` int(11) NOT NULL DEFAULT '0',
  `pBoatLic` int(11) NOT NULL DEFAULT '0',
  `pGunLic` int(11) NOT NULL DEFAULT '0',
  `pDayAfkZone` int(11) NOT NULL DEFAULT '0',
  `pDesertEagle` int(11) NOT NULL DEFAULT '0',
  `pOpis` int(11) NOT NULL DEFAULT '0',
  `pColorVIP` int(11) NOT NULL DEFAULT '1',
  `pCustomVIP` varchar(12) NOT NULL DEFAULT 'FFFFFF',
  `pFamTime` int(11) NOT NULL DEFAULT '0',
  `pChar` int(11) NOT NULL DEFAULT '0',
  `pModel` int(11) NOT NULL DEFAULT '0',
  `pPnumber` int(11) NOT NULL DEFAULT '0',
  `pPayDayHad` int(11) NOT NULL DEFAULT '0',
  `pWarns` int(11) NOT NULL DEFAULT '0',
  `punWarns` int(11) NOT NULL DEFAULT '0',
  `punWarnstime` int(11) NOT NULL DEFAULT '0',
  `pFuel` int(11) NOT NULL DEFAULT '0',
  `pRepair` int(11) NOT NULL DEFAULT '0',
  `pRobTime` int(11) NOT NULL DEFAULT '0',
  `pReportTime` int(11) NOT NULL DEFAULT '0',
  `pVerevka` int(11) NOT NULL DEFAULT '0',
  `pOtmbI4ka` int(11) NOT NULL DEFAULT '0',
  `pAutoTime` int(11) NOT NULL DEFAULT '0',
  `pAutoSkill` int(11) NOT NULL DEFAULT '0',
  `pMarried` int(11) NOT NULL DEFAULT '0',
  `pMuteTime` int(11) NOT NULL DEFAULT '0',
  `pMobile` int(11) NOT NULL DEFAULT '0',
  `pBank` int(11) NOT NULL DEFAULT '0',
  `pBoxSkill` int(11) NOT NULL DEFAULT '0',
  `pKongfuSkill` int(11) NOT NULL DEFAULT '0',
  `pKickboxSkill` int(11) NOT NULL DEFAULT '0',
  `pFightSkill` int(11) NOT NULL DEFAULT '0',
  `pFightSkil` int(11) NOT NULL DEFAULT '0',
  `pFightTime` int(11) NOT NULL DEFAULT '0',
  `pHospital` int(11) NOT NULL DEFAULT '0',
  `pDostup` int(11) NOT NULL DEFAULT '0',
  `pZakonp` int(11) NOT NULL DEFAULT '0',
  `pVipTime` int(11) NOT NULL DEFAULT '0',
  `pVipData` int(11) NOT NULL DEFAULT '0',
  `pNarcoLomka` int(11) NOT NULL DEFAULT '0',
  `pMestoJail` int(11) NOT NULL DEFAULT '0',
  `pWanted` int(11) NOT NULL DEFAULT '0',
  `pHousecash` int(11) NOT NULL DEFAULT '0',
  `pDataReg` varchar(64) NOT NULL DEFAULT '0',
  `pIpReg` varchar(64) NOT NULL DEFAULT '0',
  `pNumbercar` varchar(64) NOT NULL DEFAULT '0',
  `pEmail` varchar(64) NOT NULL DEFAULT '0',
  `pOnline` int(11) NOT NULL DEFAULT '0',
  `pGetonDate` varchar(64) NOT NULL DEFAULT '0',
  `pGetonlead` varchar(32) CHARACTER SET cp1257 NOT NULL DEFAULT '0',
  `pGetonIP` varchar(32) NOT NULL DEFAULT '0',
  `day_online` int(11) NOT NULL DEFAULT '0',
  `rulete_time` int(11) NOT NULL DEFAULT '0',
  `Texts` varchar(32) CHARACTER SET cp1251 COLLATE cp1251_bin NOT NULL DEFAULT '0, 0, 0',
  `SkinHome1` int(11) NOT NULL DEFAULT '0',
  `SkinHome2` int(11) NOT NULL DEFAULT '0',
  `SkinHome3` int(11) NOT NULL DEFAULT '0',
  `pHomez` int(11) NOT NULL DEFAULT '255',
  `satiety` int(11) NOT NULL DEFAULT '100',
  `checkip` int(11) NOT NULL DEFAULT '0',
  `keyip` varchar(32) CHARACTER SET cp1251 COLLATE cp1251_bin NOT NULL DEFAULT '0',
  `pHotvet` int(11) NOT NULL DEFAULT '0',
  `family` int(11) NOT NULL DEFAULT '0',
  `acsent` varchar(32) NOT NULL DEFAULT '0, 0, 0, 0, 0, 0, 0',
  `settings` varchar(32) NOT NULL DEFAULT '0, 0, 0, 0, 0, 0, 0, 0',
  `pQuest` varchar(32) NOT NULL DEFAULT '0, 0, 0, 0, 0, 0, 0',
  `pQuestEj` varchar(32) NOT NULL DEFAULT '0, 0, 0, 0, 0',
  `pQuestSt` int(11) NOT NULL DEFAULT '0',
  `pQuestH` int(11) NOT NULL DEFAULT '0',
  `pArmCoins` int(11) NOT NULL DEFAULT '0',
  `odet` int(11) NOT NULL DEFAULT '0',
  `one_tuneveh` varchar(78) NOT NULL DEFAULT '-1,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
  `two_tuneveh` varchar(78) NOT NULL DEFAULT '-1,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
  `one_vehcolor` varchar(11) NOT NULL DEFAULT '0,0',
  `two_vehcolor` varchar(11) NOT NULL DEFAULT '0,0',
  `voenbill` int(11) NOT NULL DEFAULT '0',
  `medcard` int(11) NOT NULL DEFAULT '0',
  `acessories` varchar(100) NOT NULL DEFAULT '0,0,0,0,0,0',
  `vigs` int(11) NOT NULL DEFAULT '0',
  `svigs` int(11) NOT NULL DEFAULT '0',
  `pGifts` int(11) NOT NULL DEFAULT '0',
  `prefix_id` int(11) NOT NULL DEFAULT '0',
  `BlackList` varchar(128) NOT NULL DEFAULT '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
  `pCMD` varchar(128) NOT NULL DEFAULT '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
  `pDonateNe` int(11) NOT NULL DEFAULT '0',
  `pDonateadm` int(11) NOT NULL DEFAULT '0',
  `pVosstAdm` int(11) NOT NULL DEFAULT '0',
  `pFamilyPoins` int(11) NOT NULL DEFAULT '0',
  `pRuleteOlvl` int(11) NOT NULL DEFAULT '0',
  `pRuleteTlvl` int(11) NOT NULL DEFAULT '0',
  `pRuleteFlvl` int(11) NOT NULL DEFAULT '0',
  `pLimits` int(11) NOT NULL DEFAULT '0',
  `pKInDCapt` int(11) NOT NULL DEFAULT '0',
  `pKInCapt` int(11) NOT NULL DEFAULT '0',
  `pDInCapt` int(11) NOT NULL DEFAULT '0',
  `pMInStr` int(11) NOT NULL DEFAULT '0',
  `pFarmCoins` float NOT NULL DEFAULT '0',
  `pFarmBank` float NOT NULL DEFAULT '0',
  `pVideoVK` int(11) NOT NULL DEFAULT '0',
  `pVideoCartaVK` int(11) NOT NULL DEFAULT '0',
  `pCompVK` int(11) NOT NULL DEFAULT '0',
  `pFarmCoinOn` int(11) NOT NULL DEFAULT '0',
  `Engine` int(11) NOT NULL DEFAULT '0',
  `Shock_absorbers` int(11) NOT NULL DEFAULT '0',
  `Bridge` int(11) NOT NULL DEFAULT '0',
  `Discs` int(11) NOT NULL DEFAULT '0',
  `Wheel` int(11) NOT NULL DEFAULT '0',
  `Bron` int(11) NOT NULL DEFAULT '0',
  `vch_online` int(11) NOT NULL DEFAULT '0',
  `pUlPlay` int(11) NOT NULL DEFAULT '0',
  `pBusinessman` int(11) NOT NULL DEFAULT '0',
  `pCar3` int(11) NOT NULL DEFAULT '462',
  `fre_tuneveh` varchar(78) NOT NULL DEFAULT '-1,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
  `fre_vehcolor` varchar(11) NOT NULL DEFAULT '0,0',
  `pReputation` int(11) NOT NULL DEFAULT '0',
  `pFClimit` float NOT NULL DEFAULT '0',
  `pSavePos` int(11) NOT NULL DEFAULT '0',
  `pPosx` float NOT NULL DEFAULT '0',
  `pPosy` float NOT NULL DEFAULT '0',
  `pPosz` float NOT NULL DEFAULT '0',
  `pEjQuest` int(11) NOT NULL DEFAULT '0',
  `fvigs` int(11) NOT NULL DEFAULT '0',
  `pYpref` varchar(32) NOT NULL DEFAULT '0',
  `pRealdonate` int(11) NOT NULL DEFAULT '0',
  `pObezbol` int(11) NOT NULL DEFAULT '0',
  `pDrugs` int(11) NOT NULL DEFAULT '0',
  `pCarPosx` float NOT NULL DEFAULT '0',
  `pCarPosy` float NOT NULL DEFAULT '0',
  `pCarPosz` float NOT NULL DEFAULT '0',
  `pCarPosc` float NOT NULL DEFAULT '0',
  `homacces` varchar(100) NOT NULL DEFAULT '0,0,0,0,0,0',
  `pGunSkin` int(11) NOT NULL DEFAULT '0',
  `pNeon` int(11) NOT NULL DEFAULT '0',
  `pKostum` int(11) NOT NULL DEFAULT '0',
  `pkOdet` int(11) NOT NULL DEFAULT '0',
  `pHomkost` int(11) NOT NULL DEFAULT '0',
  `pEat` int(11) NOT NULL DEFAULT '0',
  `pAcColor` varchar(32) NOT NULL DEFAULT '0,0,0,0,0,0',
  `pColrud` int(11) NOT NULL DEFAULT '0',
  `Description` varchar(150) NOT NULL DEFAULT 'None',
  `pSshaxta` int(11) NOT NULL DEFAULT '0',
  `pReallimit` int(11) NOT NULL DEFAULT '0',
  `pSDalno` int(11) NOT NULL DEFAULT '0',
  `pfRank` int(11) NOT NULL DEFAULT '1',
  `pQuestNG` int(11) NOT NULL DEFAULT '0',
  `pSnowCoin` int(11) NOT NULL DEFAULT '0',
  `contact_link` varchar(255) DEFAULT '',
  `pSstroitel` int(11) NOT NULL DEFAULT '0',
  `pMaterials` int(11) NOT NULL DEFAULT '0',
  PRIMARY KEY (`pID`),
  UNIQUE KEY `Name` (`Name`),
  KEY `pAlcoInvenxua` (`pAlcoInvenxua`),
  KEY `idx_fcoins` (`pFarmCoins`,`pFarmBank`),
  KEY `idx_realmoney` (`pRealdonate`),
  KEY `idx_goldcoins` (`pFamilyPoins`),
  KEY `idx_coloredore` (`pColrud`),
  KEY `idx_prefix` (`prefix_id`),
  KEY `prefix_id` (`prefix_id`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `awarnlog` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `acc_id` int(11) NOT NULL,
  `admin` varchar(24) NOT NULL,
  `date` varchar(32) NOT NULL,
  `reason` varchar(50) NOT NULL,
  `whois` varchar(24) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `baniplog` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `ip` varchar(16) NOT NULL,
  `admin` varchar(24) NOT NULL,
  `date` int(11) NOT NULL,
  `unbandate` int(11) NOT NULL,
  `reason` varchar(50) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `ip` (`ip`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `bank` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `account` int(11) NOT NULL,
  `name` varchar(20) NOT NULL,
  `number` int(5) NOT NULL,
  `owner` varchar(24) NOT NULL,
  `balance` int(11) NOT NULL DEFAULT '0',
  `password` int(4) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `account` (`account`)
) ENGINE=MyISAM  DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `banlog` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(24) NOT NULL,
  `admin` varchar(24) NOT NULL,
  `date` varchar(32) NOT NULL,
  `unbandate` int(11) NOT NULL,
  `reason` varchar(50) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `bizz` (
  `bID` int(11) NOT NULL AUTO_INCREMENT,
  `bOwner` varchar(32) NOT NULL,
  `bType` int(11) NOT NULL,
  `bPrice` int(11) NOT NULL,
  `bBuyPrice` int(11) NOT NULL,
  `bMoney` int(11) NOT NULL,
  `bLic` int(11) NOT NULL,
  `bEntrx` float NOT NULL,
  `bEntry` float NOT NULL,
  `bEntrz` float NOT NULL,
  `bExitx` float NOT NULL,
  `bExity` float NOT NULL,
  `bExitz` float NOT NULL,
  `bMenux` float NOT NULL,
  `bMenuy` float NOT NULL,
  `bMenuz` float NOT NULL,
  `bInt` int(11) NOT NULL,
  `bVirtual` int(11) NOT NULL,
  `bMIcon` int(11) NOT NULL,
  `bName` varchar(32) NOT NULL,
  `bEnter` int(11) NOT NULL,
  `bLock` int(11) NOT NULL,
  `bProduct` int(11) NOT NULL,
  `bTill` int(11) NOT NULL,
  `bLockTime` int(11) NOT NULL,
  `bMafia` int(11) NOT NULL,
  PRIMARY KEY (`bID`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `captchalog` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `account` int(11) NOT NULL,
  `ip` varchar(64) NOT NULL,
  `date` varchar(64) NOT NULL,
  `status` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `account` (`account`)
) ENGINE=MyISAM  DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `donations` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nickname` varchar(100) NOT NULL,
  `amount` decimal(10,2) NOT NULL,
  `label` varchar(255) DEFAULT NULL,
  `status` enum('pending','paid') DEFAULT 'pending',
  `created_at` datetime DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `dropped_items` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `storage_type` int(11) DEFAULT '0',
  `item_id` int(11) DEFAULT '0',
  `item_quantity` int(11) DEFAULT '0',
  `drop_time` int(11) DEFAULT '0',
  `dropped_by` int(11) DEFAULT '0',
  `obj` int(11) NOT NULL DEFAULT '0',
  `pos_x` float DEFAULT '0',
  `pos_y` float DEFAULT '0',
  `pos_z` float DEFAULT '0',
  `pos_rx` float DEFAULT '0',
  `pos_ry` float DEFAULT '0',
  `pos_rz` float DEFAULT '0',
  `pos_a` float DEFAULT '0',
  `vw` int(11) DEFAULT '0',
  `int` int(11) DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `employment_history` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name_player` varchar(24) CHARACTER SET utf8 NOT NULL DEFAULT 'no_name_player',
  `data_invite` date DEFAULT NULL,
  `data_un_invite` date DEFAULT NULL,
  `rang` int(11) DEFAULT NULL,
  `organization` varchar(50) CHARACTER SET utf8 NOT NULL DEFAULT 'no_organization',
  `organization_position` varchar(50) CHARACTER SET utf8 NOT NULL DEFAULT 'no_organization_position',
  PRIMARY KEY (`id`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `families` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `name` varchar(32) CHARACTER SET cp1251 NOT NULL,
  `owner` varchar(32) CHARACTER SET cp1251 NOT NULL,
  `time` varchar(32) CHARACTER SET cp1251 NOT NULL,
  `subowner` varchar(32) CHARACTER SET cp1251 NOT NULL DEFAULT 'no',
  `chatcolor` varchar(12) NOT NULL DEFAULT '01FCFF',
  `plimit` int(11) NOT NULL DEFAULT '255',
  `money` int(11) NOT NULL DEFAULT '0',
  `patrons` int(11) NOT NULL DEFAULT '0',
  `healths` int(11) NOT NULL DEFAULT '0',
  `sklad` int(11) NOT NULL DEFAULT '0',
  `twosowner` varchar(32) CHARACTER SET cp1251 NOT NULL DEFAULT 'no',
  `textcolor` varchar(12) NOT NULL DEFAULT 'FFCC00',
  `announcement` varchar(256) NOT NULL DEFAULT '',
  `announcement_time` int(11) NOT NULL DEFAULT '0',
  `coins` int(11) NOT NULL DEFAULT '0',
  `rep` int(11) NOT NULL DEFAULT '0',
  `ulut` int(11) NOT NULL DEFAULT '0',
  `can_invite` tinyint(2) NOT NULL DEFAULT '9',
  `can_kick` tinyint(2) NOT NULL DEFAULT '9',
  `can_promote` tinyint(2) NOT NULL DEFAULT '9',
  `can_warn` tinyint(2) NOT NULL DEFAULT '9',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `fraction_ranks` (
  `fracid` int(11) NOT NULL,
  `rang_0` varchar(40) NOT NULL,
  `rang_1` varchar(40) NOT NULL,
  `rang_2` varchar(40) NOT NULL,
  `rang_3` varchar(40) NOT NULL,
  `rang_4` varchar(40) NOT NULL,
  `rang_5` varchar(40) NOT NULL,
  `rang_6` varchar(40) NOT NULL,
  `rang_7` varchar(40) NOT NULL,
  `rang_8` varchar(40) NOT NULL,
  `rang_9` varchar(40) NOT NULL,
  `settings` varchar(20) NOT NULL DEFAULT '0,0,0,0,0',
  UNIQUE KEY `fracid` (`fracid`)
) ENGINE=MyISAM DEFAULT CHARSET=cp1251;

CREATE TABLE IF NOT EXISTS `freekassa_payments` (
  `id` int(10) NOT NULL AUTO_INCREMENT,
  `freekassaId` varchar(255) NOT NULL,
  `account` varchar(255) NOT NULL,
  `sum` float NOT NULL,
  `itemsCount` int(11) NOT NULL DEFAULT '1',
  `dateCreate` datetime NOT NULL,
  `dateComplete` datetime DEFAULT NULL,
  `status` tinyint(4) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `gangzone` (
  `id` int(4) NOT NULL AUTO_INCREMENT,
  `ginfo1` varchar(12) CHARACTER SET utf8 NOT NULL DEFAULT '0',
  `ginfo2` varchar(12) CHARACTER SET utf8 NOT NULL DEFAULT '0',
  `ginfo3` varchar(12) CHARACTER SET utf8 NOT NULL DEFAULT '0',
  `ginfo4` varchar(12) CHARACTER SET utf8 NOT NULL DEFAULT '0',
  `fraction` int(3) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `ghettolog` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `admin` varchar(24) NOT NULL,
  `type` varchar(128) NOT NULL,
  `frac` varchar(24) NOT NULL,
  `date` int(11) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `greenzone` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `grx` float NOT NULL,
  `gry` float NOT NULL,
  `grz` float NOT NULL,
  `grd` float NOT NULL,
  `grname` varchar(64) NOT NULL,
  `grvirt` int(11) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `grp_log` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `admin_name` varchar(24) NOT NULL,
  `type` varchar(128) NOT NULL,
  `name` varchar(24) NOT NULL,
  `date` int(11) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `gzlogo` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `owner_1` int(3) NOT NULL DEFAULT '0',
  `owner_2` int(3) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `house` (
  `hID` int(11) NOT NULL,
  `hEntrancex` float NOT NULL,
  `hEntrancey` float NOT NULL,
  `hEntrancez` float NOT NULL,
  `hExitx` float NOT NULL,
  `hExity` float NOT NULL,
  `hExitz` float NOT NULL,
  `hOwner` varchar(28) NOT NULL,
  `hValue` int(11) NOT NULL,
  `hHel` int(11) NOT NULL,
  `hInt` int(11) NOT NULL,
  `hLock` int(11) NOT NULL,
  `hOwned` int(11) NOT NULL,
  `hTakings` int(11) NOT NULL,
  `hVec` int(11) NOT NULL,
  `hKlass` int(11) NOT NULL,
  `hVehSost` int(11) NOT NULL,
  `hCarx` float NOT NULL,
  `hCary` float NOT NULL,
  `hCarz` float NOT NULL,
  `hCarc` float NOT NULL,
  `hNark` int(11) NOT NULL,
  `hMoney` int(11) NOT NULL,
  `hMatel` int(11) NOT NULL,
  `hduggl` int(11) NOT NULL,
  `hak47` int(11) NOT NULL,
  `hshotgun` int(11) NOT NULL,
  `hm4` int(11) NOT NULL,
  `hsdpist` int(11) NOT NULL,
  `hrifle` int(11) NOT NULL,
  `hsmg` int(11) NOT NULL,
  `hdrugs` int(11) NOT NULL,
  `hscar` int(11) NOT NULL DEFAULT '1',
  PRIMARY KEY (`hID`)
) ENGINE=MyISAM DEFAULT CHARSET=cp1251;

CREATE TABLE IF NOT EXISTS `mayor` (
  `Name` varchar(64) NOT NULL,
  `pick` int(11) NOT NULL,
  `times` varchar(24) NOT NULL
) ENGINE=MyISAM DEFAULT CHARSET=utf8;

CREATE TABLE IF NOT EXISTS `meria` (
  `Kazna` int(11) NOT NULL,
  `Nalog` int(11) NOT NULL
) ENGINE=MyISAM DEFAULT CHARSET=cp1251;

CREATE TABLE IF NOT EXISTS `music_favorites` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `pID` int(11) NOT NULL,
  `track_id` int(11) NOT NULL,
  `added_date` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_favorite` (`pID`,`track_id`),
  KEY `pID` (`pID`),
  KEY `track_id` (`track_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `music_playlists` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `pID` int(11) NOT NULL,
  `name` varchar(255) NOT NULL,
  `description` text,
  `created_date` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `pID` (`pID`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `music_playlist_tracks` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `playlist_id` int(11) NOT NULL,
  `track_id` int(11) NOT NULL,
  `position` int(11) DEFAULT '0',
  `added_date` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `unique_playlist_track` (`playlist_id`,`track_id`),
  KEY `playlist_id` (`playlist_id`),
  KEY `track_id` (`track_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `music_tracks` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `pID` int(11) NOT NULL,
  `title` varchar(255) NOT NULL,
  `artist` varchar(255) NOT NULL,
  `file_path` varchar(500) NOT NULL,
  `status` enum('pending','approved','rejected') DEFAULT 'pending',
  `duration` int(11) DEFAULT '0',
  `upload_date` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `plays_count` int(11) DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `pID` (`pID`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `nakazlog` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `admin` varchar(24) NOT NULL,
  `type` varchar(128) NOT NULL,
  `name` varchar(24) NOT NULL,
  `date` int(11) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `news` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `Text` varchar(2000) NOT NULL,
  `Date` varchar(40) NOT NULL,
  `title` varchar(120) NOT NULL,
  `Dev` varchar(32) NOT NULL,
  `img` varchar(300) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `objects` (
  `id` int(11) NOT NULL,
  `model` int(11) NOT NULL,
  `x` float NOT NULL,
  `y` float NOT NULL,
  `z` float NOT NULL,
  `rx` float NOT NULL,
  `ry` float NOT NULL,
  `rz` float NOT NULL,
  `system` int(11) NOT NULL DEFAULT '0'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `other` (
  `FracBank[0][fLsnews]` int(11) NOT NULL,
  `FracBank[0][fBallas]` int(11) NOT NULL,
  `FracBank[0][fVagos]` int(11) NOT NULL,
  `FracBank[0][fGrove]` int(11) NOT NULL,
  `FracBank[0][fAztek]` int(11) NOT NULL,
  `FracBank[0][fRifa]` int(11) NOT NULL,
  `FracBank[0][fAmmo]` int(11) NOT NULL,
  `FracBank[0][fBallasn]` int(11) NOT NULL,
  `FracBank[0][fVagosn]` int(11) NOT NULL,
  `FracBank[0][fGroven]` int(11) NOT NULL,
  `FracBank[0][fAztekn]` int(11) NOT NULL,
  `FracBank[0][fRifan]` int(11) NOT NULL,
  `MafiaBank[0][nLcn]` int(11) NOT NULL,
  `MafiaBank[0][nYakuza]` int(11) NOT NULL,
  `MafiaBank[0][nRm]` int(11) NOT NULL,
  `MafiaBank[0][nBikers]` int(11) NOT NULL,
  `armmatbi` int(11) NOT NULL,
  `armmatsf` int(11) NOT NULL,
  `rifamatbi` int(11) NOT NULL,
  `ballasmatbi` int(11) NOT NULL,
  `aztekmatbi` int(11) NOT NULL,
  `vagosmatbi` int(11) NOT NULL,
  `groovmatbi` int(11) NOT NULL,
  `lspdmatbi` int(11) NOT NULL,
  `fbimats` int(11) NOT NULL,
  `yakuzamats` int(11) NOT NULL,
  `rmmats` int(11) NOT NULL,
  `lcnmats` int(11) NOT NULL,
  `sfpdmats` int(11) NOT NULL,
  `lvpdmats` int(11) NOT NULL,
  `bikersmatbi` int(11) NOT NULL,
  `sklads` varchar(32) NOT NULL DEFAULT '0, 0, 0, 0, 0'
) ENGINE=MyISAM DEFAULT CHARSET=cp1251;

CREATE TABLE IF NOT EXISTS `promo` (
  `name` varchar(24) NOT NULL,
  `activate` int(11) NOT NULL DEFAULT '0',
  `block` int(11) NOT NULL DEFAULT '0',
  `nactivations` int(11) NOT NULL DEFAULT '0',
  `aktivacii` int(11) NOT NULL DEFAULT '0',
  `typepriz` int(11) NOT NULL DEFAULT '0',
  `amountpriz` int(11) NOT NULL DEFAULT '0',
  `fivelevel` int(11) NOT NULL DEFAULT '0'
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

CREATE TABLE IF NOT EXISTS `promo_activations` (
  `account_id` int(11) NOT NULL,
  `name_promo` varchar(32) CHARACTER SET utf8 NOT NULL,
  `type_promo` int(11) NOT NULL
) ENGINE=MyISAM DEFAULT CHARSET=cp1251;

CREATE TABLE IF NOT EXISTS `setname` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `account` int(11) NOT NULL,
  `old_nick` varchar(24) NOT NULL DEFAULT 'Unknown',
  `new_nick` varchar(24) NOT NULL,
  `date` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  KEY `account` (`account`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `site_news` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `title` varchar(255) NOT NULL,
  `description` text CHARACTER SET utf8mb4 NOT NULL,
  `link_url` varchar(500) DEFAULT NULL,
  `link_text` varchar(100) DEFAULT NULL,
  `display_order` int(11) DEFAULT '0',
  `is_active` tinyint(1) DEFAULT '1',
  `created_by` varchar(24) NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `site_news_images` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `news_id` int(11) NOT NULL,
  `image_path` varchar(500) NOT NULL,
  `image_name` varchar(255) NOT NULL,
  `display_order` int(11) DEFAULT '0',
  `created_at` timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `news_id` (`news_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `sms_blacklist` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `player_id` int(11) NOT NULL,
  `blocked_player_id` int(11) NOT NULL,
  `blocked_name` varchar(24) NOT NULL,
  `timestamp` int(11) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `player_blocked` (`player_id`,`blocked_player_id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8 ;

CREATE TABLE IF NOT EXISTS `transfers_log` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `account` int(11) NOT NULL,
  `number` int(5) NOT NULL,
  `act` int(3) NOT NULL,
  `summa` int(11) NOT NULL,
  `trasfer_number` int(11) NOT NULL,
  `nick` varchar(32) CHARACTER SET utf8 NOT NULL,
  `date` varchar(32) CHARACTER SET utf8 NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=MyISAM  DEFAULT CHARSET=cp1251 ;

CREATE TABLE IF NOT EXISTS `unitpay_payments` (
  `id` int(10) NOT NULL AUTO_INCREMENT,
  `unitpayId` varchar(255) NOT NULL,
  `account` varchar(255) NOT NULL,
  `sum` float NOT NULL,
  `itemsCount` int(11) NOT NULL DEFAULT '1',
  `dateCreate` datetime NOT NULL,
  `dateComplete` datetime DEFAULT NULL,
  `status` tinyint(4) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB  DEFAULT CHARSET=utf8 ;
