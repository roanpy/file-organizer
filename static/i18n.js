/* Lightweight local UI language adaptation. No network translation is used. */
(function () {
    const translations = {
        'AI 匹配已有': 'AI matched existing',
        '本地匹配': 'Local match',
        '本地规则': 'Local rule',
        '默认目录': 'Default folder',
        '手动选择': 'Manual choice',
        'AI 判断与已有软件为同一产品': 'AI identified the same product in the library',
        'AI 根据软件名称和现有目录推荐': 'AI suggested a folder from the file name and existing folders',
        '已匹配到目标目录中的现有软件': 'Matched an existing file in a target folder',
        '按名称、关键词或目录规则推荐': 'Suggested by name, keyword or folder rules',
        '使用分类默认目录': 'Using the category default folder',
        '已手动选择目标目录': 'Target folder chosen manually',
        '清理前请为每个分组至少勾选一个保留版本': 'Select at least one version to keep in each group before cleanup.',
        '目标已更新，源文件已变化并保留，请重新扫描': 'Target updated. The changed source was kept. Scan again.',
        '无法读取保护规则，请检查锁定和清理策略文件': 'Cannot read protection rules. Check the lock and retention files.',
        '请先重新加载清理策略': 'Reload the cleanup policy before saving.',
        '文件已变化，请重新扫描后再处理': 'Files changed. Scan again before continuing.',
        '无法核对文件，请检查目录后重新扫描': 'Cannot verify files. Check the folder and scan again.',
        '本地模型不可用，已使用本地规则': 'Local model unavailable. Using local rules.',
        '本地模型服务不可用': 'Local model service unavailable',
        'oMLX 模型验证失败': 'oMLX model verification failed',
        'Ollama 模型不可用，已使用本地规则': 'Ollama model unavailable. Using local rules.',
        'Ollama 服务不可用': 'Ollama service unavailable',
        'Ollama 模型验证失败': 'Ollama model verification failed',
        '检测模型中…': 'Detecting models…', '请选择模型': 'Select a model',
        '请选择可用模型': 'Choose an available model',
        '没有可用的对话模型': 'No chat models available',
        '最新版': 'Newest', '旧版': 'Older', '同版本': 'Same version',
        '较早修改': 'Modified earlier', '同时修改': 'Same time', '最近修改': 'Modified latest',
        '需核对': 'Check version', '未匹配': 'No match', '待入库': 'Move', '待清理': 'Delete',
        '锁定此版本': 'Lock this version', '解锁此版本': 'Unlock this version',
        '已锁定': 'Locked', '策略保护': 'Policy protected',
        'AI 推荐目录': 'AI folder', 'AI 辅助': 'AI assisted',
        '修改 ': 'Mod ',
        '确认处理计划': 'Review Operation Plan',
        '查看详情': 'Details',
        '收起详情': 'Hide details',
        '还有 ': 'And ',
        ' 个未显示': ' more',
        'oMLX (本地)': 'oMLX (Local)',
        '取消策略': 'Reset policy',
        '已连接': 'Connected',
        '连接正常': 'Connected',
        '已配置，未实时验证': 'Configured (not tested)',
        '配置已保存': ' configuration saved',
        '没有可处理的文件': 'No files to process',
        '没有需要处理的文件': 'Nothing to process',
        '个受保护版本已跳过': ' protected versions skipped',
        '个目标已存在并跳过': ' existing targets skipped',
        '为保护已有文件，已跳过 ': '; skipped ',
        ' 个清理项': ' cleanup items to protect existing files',
        '未命名分组': 'Untitled group',
        '未知': 'Unknown',
        '此分组永不清理': 'Never clean up this group',
        '组疑似重复': ' duplicate groups',
        '已保存，留空保持不变': 'Saved; leave blank to keep',
        '关闭处理计划': 'Close operation plan',
        '关闭通知': 'Close notification',
        '查重分析失败': 'Cleanup scan failed',
        '匹配已有': 'Matched existing',
        '已设置：': 'Set: ',
        '保留最近 ': 'keep latest ',
        '永不自动清理': 'never auto-clean',
        '已取消 ': 'Removed policy for ',
        ' 的保留策略': '',
        '转移至: ': 'Moved to: ',
        '已删除': 'Deleted',
        '锁定状态保存失败': 'Could not save lock',
        'AI 未配置，已使用本地规则': 'AI unavailable. Using local rules.',
        '未收到 AI 建议，已保留本地结果': 'No AI advice. Local results retained.',
        '多个源文件指向同一目标，请调整目录': 'Choose separate folders for files with identical destinations.',
        '同名冲突': 'Name conflicts', '覆盖并执行': 'Overwrite and run',
        '同名待确认': 'Conflict to review',
        '跳过同名文件时，本批次不清理旧版。': 'Skipping conflicts also skips cleanup for this batch.',
        '锁定按文件路径保存，防止清理和同名覆盖。普通勾选仅对本次操作生效。': 'Locks persist by path and prevent cleanup and overwrites. Checkboxes apply only to this batch.',
        '跳过同名并执行': 'Skip conflicts and run',
        '文件入库扫描': 'Scan Inbox',
        '生成清理计划': 'Build Cleanup Plan',
        '批量入库整理': 'Organize Files',
        '执行清理计划': 'Run Cleanup Plan',
        '已开启 AI 智能辅助': 'AI assistance enabled',
        '已关闭 AI (如需 AI 智能辅助请开启)': 'AI is off (turn it on for assistance)',
        '总数': 'Total',
        '源目录': 'Source',
        '目标目录': 'Target',
        '配置路径': 'Configured Paths',
        '分组': 'Groups',
        '整理模式': 'Organize Mode',
        '清理模式': 'Cleanup Mode',
        '入库模式': 'Organize Mode',
        '清理计划': 'Cleanup Plan',
        '点击“文件入库扫描”匹配已有版本': 'Scan Inbox to match existing versions',
        '找到 ': 'Matched ',
        ' 个匹配组': ' groups',
        '正在扫描重复文件...': 'Scanning for duplicate files...',
        '等待入库分析': 'Waiting for an inbox scan',
        '点击顶部 "文件入库扫描" 按钮，将源目录文件与目标目录智能匹配分组': 'Click "Scan Inbox" above to match source files with the target library',
        '系统设置': 'System Settings',
        '通用设置': 'General',
        '文件格式': 'File Formats',
        '清理策略': 'Cleanup Policy',
        'AI 模型': 'AI Models',
        '源目录 (扫描目录)': 'Source folder',
        '浏览': 'Browse',
        '文件分类管理': 'File Category Management',
        '新增分类': 'Add Category',
        '历史版本保留': 'Version Retention',
        '默认保留最近版本数': 'Default versions to keep',
        '用于没有单独策略的文件分组。填 0 表示不自动勾选最近版本。': 'Used for groups without a specific policy. Use 0 to avoid automatic keep selections.',
        '排除清理关键词': 'Protected cleanup keywords',
        '文件名或分组名称包含这些关键词时，会在清理计划中受保护。': 'Files or groups containing these keywords are protected from cleanup.',
        '排除清理目录': 'Protected cleanup folders',
        '位于这些目录下的文件不会进入批量清理队列。': 'Files under these folders are excluded from batch cleanup.',
        '未配置': 'Not configured',
        '已配置': 'Configured',
        '验证连接': 'Test Connection',
        '保存': 'Save',
        '保存设置': 'Save Settings',
        '配置 / 修改': 'Configure / Edit',
        'Ollama (本地)': 'Ollama (Local)',
        '请先验证连接': 'Test the connection first',
        '操作历史': 'Operation History',
        '选择目录': 'Choose Folder',
        '上级': 'Parent',
        '取消': 'Cancel',
        '选择当前目录': 'Choose This Folder',
        '新增文件分类': 'Add File Category',
        '分类 ID (英文小写，无空格)': 'Category ID (lowercase English, no spaces)',
        '分类名称': 'Category name',
        '文件格式 (逗号分隔)': 'File formats (comma-separated)',
        '确定': 'Confirm',
        '使用说明': 'Help',
        '请确认': 'Please Confirm',
        '开启/关闭 AI 智能分析': 'Toggle AI assistance',
        '选择 AI 模型': 'Choose an AI model',
        '未检查': 'Not checked',
        '关闭设置': 'Close settings',
        '打开设置': 'Open settings',
        '刷新': 'Refresh',
        '刷新文件列表': 'Refresh file list',
        '历史': 'History',
        '查看操作历史': 'View operation history',
        '帮助': 'Help',
        '打开使用说明': 'Open help',
        '关闭操作历史': 'Close operation history',
        '关闭目录选择': 'Close folder chooser',
        '关闭新增分类': 'Close add category dialog',
        '关闭使用说明': 'Close help',
        '关闭确认窗口': 'Close confirmation dialog',
        'AI 分析中...': 'AI analysis...',
        '规则匹配中...': 'Matching with local rules...',
        '分析中...': 'Analyzing...',
        '测试中...': 'Testing...',
        '连接成功！': 'Connection successful!',
        '空目录': 'Empty folder',
        '暂无操作记录': 'No operation history',
        '删除': 'Delete',
        '跳过': 'Skip',
        '保留': 'Keep',
        '策略：': 'Policy: ',
        '根目录 (匹配)': 'root (matched)',
        ' (根目录)': ' (root)',
        '将替换/删除': 'Replace/Delete',
        '已保护': 'Protected',
        '可清理': 'Cleanable',
        '1 个文件': '1 file',
        '个文件': ' files',
        '根目录': 'root',
        '版本 ': 'Version ',
        '默认：保留最近 ': 'Default: keep latest ',
        '策略：保留最近 ': 'Policy: keep latest ',
        '个版本': ' versions',
        '入库转移': 'Inbox transfers',
        '旧版清理': 'Old versions to clean',
        '受保护跳过': 'Protected skips',
        '未选目标': 'No target selected',
        '待清理文件预览': 'Cleanup preview',
        '未选择目标目录，将跳过转移': 'No target folder; transfers will be skipped',
        '受保护版本，不会删除': 'Protected versions will not be deleted',
        '覆盖同名文件': 'Overwrite existing files',
        '执行': 'Run',
        '有匹配': 'Matched',
        '目标目录': 'Target folder',
        '源目录': 'Source folder',
        '默认规则': 'Default rule',
        '还原': 'Restore',
        '删除分类': 'Delete category',
        '保留2版': 'Keep 2 versions',
        '永不清理': 'Never clean up',
        '取消此分组的保留策略': 'Cancel this group retention policy',
        '移除此组 (不影响文件)': 'Remove this group (files are unchanged)',
        '选择目标...': 'Choose target...',
        '未配置目录': 'No folder configured',
        '未识别版本，显示文件修改日期': 'No version found; showing modified date',
        '此文件受保留策略保护': 'Protected by retention policy',
        '配置目录': 'Configure folders',
        '配置 AI 模型': 'Configure an AI model',
        '审核分组': 'Review groups',
        '执行处理': 'Run the operation',
        '核心功能说明': 'Core Features',
        '跨格式查重': 'Cross-format matching',
        '保留策略': 'Retention policy',
        '手动保留规则': 'Manual keep rules',
        '默认策略': 'Default policy',
        '全局策略': 'Global policy',
        'AI 建议': 'AI suggestion',
        '转移失败保护': 'Transfer failure protection',
        '自定义分类': 'Custom categories',
        'AI 模型状态指示灯': 'AI model status indicators',
        '本地配置与安全': 'Local configuration and security',
        '配置位置': 'Configuration location',
        '密钥处理': 'Key handling',
        '文件权限': 'File permissions',
        '依赖方式': 'Dependency model',
        '批量入库整理说明': 'Batch organization',
        '转移操作': 'Transfer operation',
        '清理操作': 'Cleanup operation',
        '安全确认': 'Confirmation',
        '安全边界': 'Safety boundaries',
        '变体保护': 'Variant protection',
        '小技巧': 'Tips',
        '加载配置失败': 'Configuration load failed',
        '设置已保存': 'Settings saved',
        '保存失败': 'Save failed',
        '清理策略已重新加载': 'Cleanup policy reloaded',
        '加载清理策略失败': 'Failed to load cleanup policy',
        '清理策略已保存': 'Cleanup policy saved',
        '保存清理策略失败': 'Failed to save cleanup policy',
        '目标目录已更新': 'Target folder updated',
        '格式已更新': 'Formats updated',
        '格式冲突': 'Format conflict',
        '请输入分类 ID': 'Enter a category ID',
        '请输入分类名称': 'Enter a category name',
        '请输入文件格式': 'Enter file formats',
        '分类 ID 只能包含小写字母和数字': 'Category ID can only contain lowercase letters and numbers',
        '分析正在进行中...': 'Analysis is already running...',
        '请等待当前操作完成': 'Please wait for the current operation to finish.',
        '源目录没有可分析的文件': 'No supported files found in the source folder',
        '已使用本地规则继续': '; continuing with local rules',
        '分析失败': 'Analysis failed',
        '分析完成': 'Analysis complete',
        '清理计划已生成': 'Cleanup plan generated',
        '，重新生成清理计划后生效': '; effective after rebuilding the cleanup plan',
        '个文件未选择目标目录，不会被转移': ' files have no target folder and will not be transferred',
        '清理分析失败': 'Cleanup analysis failed',
        'AI 分析完成': 'AI analysis complete',
        '已加载': 'Loaded',
        '条 AI 建议': ' AI recommendations',
        'AI 建议保留': 'Keep per AI suggestion',
        '分类已删除': 'Category deleted',
        '分类已创建': 'Category created',
        '已还原': 'Restored',
        '无法识别分组名称': 'Unable to identify the group name',
        '保存保留策略失败': 'Failed to save retention policy',
        '取消保留策略失败': 'Failed to cancel retention policy',
        '处理完成': 'Processing complete',
        '转移完成': 'Transfer complete',
        '成功': ' succeeded',
        '失败': ' failed',
        '已存在跳过': ' existing, skipped',
        '删除': 'Delete',
        '连接失败': 'Connection failed',
        '加载失败': 'Load failed',
        '正在连接': 'Connecting',
        '系统工具': 'system tools',
        '签名包': 'signed packages',
        '归档资料': 'archived documents',
        '文档资料': 'Documents',
        'Mac 应用': 'Mac apps',
        'iOS 应用': 'iOS apps',
        'Windows 应用': 'Windows apps',
        '：': ': '
    };

    const requestedLocale = new URLSearchParams(window.location.search).get('locale');
    const systemLocale = requestedLocale || navigator.language || navigator.userLanguage || 'en-US';
    const isChinese = /^zh(?:[-_]|$)/i.test(systemLocale);
    const locale = isChinese ? 'zh-CN' : systemLocale;
    const pairs = Object.entries(translations).sort((a, b) => b[0].length - a[0].length);

    function translate(value) {
        if (isChinese || typeof value !== 'string') return value;
        return pairs.reduce((text, [source, target]) => text.replaceAll(source, target), value);
    }

    function translateRoot(root) {
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
        const textNodes = [];
        while (walker.nextNode()) textNodes.push(walker.currentNode);
        textNodes.forEach(node => {
            if (!node.parentElement || ['SCRIPT', 'STYLE'].includes(node.parentElement.tagName)) return;
            const translated = translate(node.nodeValue);
            if (translated !== node.nodeValue) node.nodeValue = translated;
        });

        root.querySelectorAll?.('[title], [aria-label], [placeholder], [data-tooltip]').forEach(element => {
            ['title', 'aria-label', 'placeholder', 'data-tooltip'].forEach(attribute => {
                if (element.hasAttribute(attribute)) {
                    const current = element.getAttribute(attribute);
                    const translated = translate(current);
                    if (translated !== current) element.setAttribute(attribute, translated);
                }
            });
        });
    }

    function initialize() {
        document.documentElement.lang = locale;
        if (isChinese) return;
        translateRoot(document.body);
        const observer = new MutationObserver(mutations => {
            mutations.forEach(mutation => {
                if (mutation.type === 'characterData') translateRoot(mutation.target.parentElement || document.body);
                if (mutation.type === 'childList') mutation.addedNodes.forEach(node => {
                    if (node.nodeType === Node.ELEMENT_NODE) translateRoot(node);
                    if (node.nodeType === Node.TEXT_NODE) node.nodeValue = translate(node.nodeValue);
                });
                if (mutation.type === 'attributes') {
                    const current = mutation.target.getAttribute(mutation.attributeName);
                    const translated = translate(current);
                    if (translated !== current) mutation.target.setAttribute(mutation.attributeName, translated);
                }
            });
        });
        observer.observe(document.body, {
            subtree: true,
            childList: true,
            characterData: true,
            attributes: true,
            attributeFilter: ['title', 'aria-label', 'placeholder', 'data-tooltip']
        });
    }

    window.FileOrganizerI18n = { locale, isChinese, translate };
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initialize, { once: true });
    } else {
        initialize();
    }
})();
