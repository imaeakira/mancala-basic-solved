// 公開時は https://huggingface.co/datasets/OWNER/REPO/resolve/40桁のcommit/ に変更。
// トークンを置かない。main のような可変の版を使わない。
export const DATA_BASE='./data/';
// 公開先のフォルダー名。prepare_pages.py は data を設定する。同梱表は v2 のまま。
export const DATA_FOLDER='v2';
// 索引を同梱した時だけ設定。公開のコミットとフォルダーが完全に一致する表に使う。
export const INDEX_BASE='';
export const INDEX_SOURCE='';
// 公開用の組み立てだけで有効にする小さい序盤表。開発用の既存表はそのまま。
export const EARLY_BASE='';
export const EARLY_MIN=45;
export const FALLBACK_BASE='./data/';
export const FALLBACK_MAX=20;
// 49 は高い石数の同梱を使わない。--bundle で全区画のそろった層だけ指定する。
export const FALLBACK_SPARSE_MIN=49;
export const GITHUB_URL='';
export const ARTICLE_URL='';
