package android.database; public interface Cursor extends AutoCloseable {boolean moveToNext();String getString(int n);boolean isNull(int n);long getLong(int n);void close();}
