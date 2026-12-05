"""从主项目 web/dist 同步生成安卓内嵌版页面，并打入 App 专属差异。

用法：在仓库根（android-client）执行 python sync_from_main.py
前提：主项目 web/dist/index.html 已是最新版本。

差异内容：
1. 首页"安卓客户端"按钮指向 GitHub Releases（App 内跳系统浏览器），而非站内 /download.html
2. 注入 app-version.js 声明当前构建版本
3. 注入应用内更新提示条（读取 /downloads/app-update.json）
"""
import pathlib

REPO_ROOT = pathlib.Path(__file__).resolve().parent
MAIN = REPO_ROOT.parent / "web" / "dist"
ANDROID = REPO_ROOT / "web" / "dist"

APP_VERSION_JS = """window.STOCK_MONITOR_APP_BUILD = {
    versionCode: __VERSION_CODE__,
    versionName: "__VERSION_NAME__"
};
"""

BANNER_CSS = """
        /* 应用内更新提示条（仅 App 内嵌版出现） */
        .update-banner {
            position: fixed;
            left: 16px;
            right: 16px;
            bottom: calc(16px + env(safe-area-inset-bottom));
            z-index: 900;
            display: flex;
            align-items: center;
            gap: 12px;
            justify-content: space-between;
            flex-wrap: wrap;
            background: var(--surface-raised);
            border: 1px solid var(--border-strong);
            border-radius: 10px;
            box-shadow: 0 12px 36px rgba(3, 6, 10, 0.25);
            padding: 12px 14px;
        }

        .update-banner .update-title {
            font-size: 13px;
            font-weight: 700;
            color: var(--text);
        }

        .update-banner .update-desc {
            font-size: 12px;
            color: var(--muted);
            margin-top: 2px;
        }

        .update-banner .update-actions {
            display: flex;
            gap: 8px;
            align-items: center;
        }

        .update-banner .update-btn {
            border-radius: 6px;
            padding: 7px 12px;
            font-size: 12px;
            font-weight: 600;
            text-decoration: none;
            cursor: pointer;
            border: 1px solid var(--border-strong);
            background: var(--surface);
            color: var(--muted);
        }

        .update-banner .update-btn.primary {
            background: var(--accent);
            border-color: var(--accent);
            color: #fff;
        }

        @media (min-width: 769px) {
            .update-banner {
                left: auto;
                right: 18px;
                bottom: 18px;
                width: min(420px, calc(100% - 36px));
            }
        }
"""

BANNER_HTML = """
    <div class="update-banner hidden" id="updateBanner">
        <div class="update-text">
            <div class="update-title">新版本 v<span id="updateVerName"></span> 可用</div>
            <div class="update-desc" id="updateDesc"></div>
        </div>
        <div class="update-actions">
            <button type="button" class="update-btn" onclick="dismissAppUpdate()">忽略</button>
            <a class="update-btn primary" id="updateLink" href="#" target="_blank" rel="noopener noreferrer">前往更新</a>
        </div>
    </div>
"""

BANNER_JS = """
    <script>
        // 应用内更新检查：读取服务器版本清单，发现新版本时显示提示条
        (function () {
            const BUILD = window.STOCK_MONITOR_APP_BUILD;
            if (!BUILD || !window.StockMonitorRuntime) return;
            const DISMISS_KEY = 'app_update_dismissed_code';
            let remoteCode = 0;

            function showBanner(manifest) {
                remoteCode = Number(manifest.versionCode || 0);
                document.getElementById('updateVerName').textContent = manifest.versionName || '';
                const lines = Array.isArray(manifest.changelog) ? manifest.changelog : [];
                document.getElementById('updateDesc').textContent = lines[0] || '新版本已发布，建议尽快更新';
                document.getElementById('updateLink').href = runtime.apiUrl(manifest.apkUrl);
                document.getElementById('updateBanner').classList.remove('hidden');
            }

            window.dismissAppUpdate = function () {
                try {
                    if (remoteCode) {
                        localStorage.setItem(DISMISS_KEY, String(remoteCode));
                    }
                } catch {}
                document.getElementById('updateBanner').classList.add('hidden');
            };

            async function checkAppUpdate() {
                try {
                    const res = await fetch(runtime.apiUrl('/downloads/app-update.json'), runtime.fetchOptions({ cache: 'no-store' }));
                    if (!res.ok) return;
                    const manifest = await res.json();
                    const remote = Number(manifest && manifest.versionCode || 0);
                    const current = Number(BUILD.versionCode || 0);
                    if (!remote || remote <= current) return;
                    let dismissed = 0;
                    try { dismissed = Number(localStorage.getItem(DISMISS_KEY) || 0); } catch {}
                    if (dismissed === remote) return;
                    showBanner(manifest);
                } catch {}
            }

            if (document.readyState === 'loading') {
                document.addEventListener('DOMContentLoaded', checkAppUpdate, { once: true });
            } else {
                checkAppUpdate();
            }
        })();
    </script>
"""

WEB_BUTTON = """                    <a class="apk-download-btn"
                       href="/download.html"
                       title="进入安卓客户端下载页">安卓客户端</a>"""
APP_BUTTON = """                    <a class="apk-download-btn"
                       href="https://github.com/kof2000git/chinastockmonitoring_app/releases"
                       target="_blank"
                       rel="noopener noreferrer"
                       title="前往 GitHub Releases 下载最新 APK">下载安卓客户端</a>"""

RUNTIME_TAG = '    <script src="app-runtime.js?v=20261126-commercial-ui"></script>'
VERSION_TAG = '    <script src="app-version.js?v=1011"></script>'


def main():
    index_src = (MAIN / "index.html").read_text(encoding="utf-8")

    assert WEB_BUTTON in index_src, "web 按钮片段未匹配，检查主项目 index.html"
    index_out = index_src.replace(WEB_BUTTON, APP_BUTTON, 1)

    assert RUNTIME_TAG in index_out, "app-runtime 标签未匹配"
    index_out = index_out.replace(RUNTIME_TAG, RUNTIME_TAG + "\n" + VERSION_TAG, 1)

    assert index_out.count("</style>") >= 1
    index_out = index_out.replace("</style>", BANNER_CSS + "    </style>", 1)
    assert index_out.count("</body>") == 1
    index_out = index_out.replace("</body>", BANNER_HTML + BANNER_JS + "</body>", 1)

    (ANDROID / "index.html").write_text(index_out, encoding="utf-8")
    print("index.html ->", ANDROID / "index.html", len(index_out), "chars")

    for name in ["market.html", "app-runtime.js", "app-config.js"]:
        src = (MAIN / name).read_text(encoding="utf-8")
        (ANDROID / name).write_text(src, encoding="utf-8")
        print(f"{name} synced")

    # app-version.js 只在本地文件缺失或未定制时重建（版本号通常手动维护）
    version_file = ANDROID / "app-version.js"
    if not version_file.exists():
        version_file.write_text(
            APP_VERSION_JS.replace("__VERSION_CODE__", "11").replace("__VERSION_NAME__", "1.0.11"),
            encoding="utf-8",
        )
        print("app-version.js created (default 11 / 1.0.11)")


if __name__ == "__main__":
    main()
