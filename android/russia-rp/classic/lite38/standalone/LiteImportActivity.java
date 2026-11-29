package com.russiarp.moscow.setup;

import java.io.File;

/** Reuse an existing HD world when available, keeping Lite's writable copy separate. */
public final class LiteImportActivity extends CacheImportActivity {
    @Override protected String worldDirectory() { return "RMLT"; }

    @Override protected File sourceDirectory(File volume) {
        File hd = new File(volume,"RMHD");
        if (new File(hd,"SAMP/settings.ini").isFile()
                && new File(hd,"texdb/gta3/gta3.dxt.dat").length() > 0) {
            return hd;
        }
        return super.sourceDirectory(volume);
    }
}
