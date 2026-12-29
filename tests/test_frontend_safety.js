const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const document = {
    addEventListener() {},
    createElement(tagName) {
        const element = {
            tagName: tagName.toUpperCase(),
            className: '',
            textContent: '',
            value: '',
            selected: false,
            children: [],
            replaceChildren(...children) { this.children = children; },
        };
        return element;
    },
    querySelector() { return null; },
};

const context = {
    window: {},
    document,
    navigator: { language: 'en-US' },
    console,
    setTimeout() {},
    clearTimeout() {},
    setInterval() {},
    clearInterval() {},
    fetch: async () => ({ ok: true, json: async () => ({}) }),
};
vm.createContext(context);
// The harness executes only repository-owned source in an isolated VM with no network or user input.
// codeql[js/code-injection]
vm.runInContext(fs.readFileSync('static/app.js', 'utf8'), context);
const renderGroupsOriginal = context.renderGroups;

const target = {location:'target'};
for (const [file, checked, conflict, skip, hintText, deletable] of [
    [target, false, false, false, '待清理', true],
    [target, false, true, false, '同名待确认', false],
    [target, false, false, true, '跳过', false],
    [{...target, locked:true}, false, true, false, '已锁定', false],
    [{...target, retention_protected:true}, false, false, false, '策略保护', false],
    [{location:'source'}, false, false, false, '跳过', false]
]) {
    const decision = context.fileDecision(file, checked, conflict, skip);
    assert.equal(decision.decisionHint, hintText);
    assert.equal(decision.isDeleteCandidate, deletable);
}

const hostile = '"><img src=x onerror=alert(1)>';
const select = { value: '', children: [], replaceChildren(...children) { this.children = children; } };
context.replaceSelectOptions(select, [hostile]);
assert.equal(select.children[0].value, hostile);
assert.equal(select.children[0].textContent, hostile);

const classes = new Set(['file-row', 'target', 'delete-candidate']);
const hint = { textContent: '将替换/删除', title: '' };
const row = {
    dataset: { path: '' },
    classList: {
        contains(value) { return classes.has(value); },
        toggle(value, enabled) { enabled ? classes.add(value) : classes.delete(value); },
    },
    querySelector(selector) {
        if (selector === 'input[type="checkbox"]') return checkbox;
        if (selector === '.file-decision-hint') return hint;
        return null;
    },
};
const checkbox = { checked: false, closest() { return row; } };
const specialPath = '/tmp/Tool "]\\.dmg';
row.dataset.path = specialPath;
const card = {
    querySelectorAll(selector) {
        assert.equal(selector, '.file-row');
        return [
            { dataset: { path: '/tmp/other.dmg' }, querySelector() { return null; } },
            row,
        ];
    },
};
document.querySelector = selector => {
    assert.equal(selector, '.group-card[data-group="3"]');
    return card;
};
assert.equal(context.findFileCheckbox(3, specialPath), checkbox);
context.syncFileSelectionUI(3, specialPath, true);
assert.equal(checkbox.checked, true);
assert.equal(classes.has('delete-candidate'), false);
assert.equal(hint.textContent, '保留');

const notification = { children: [], replaceChildren(...children) { this.children = children; } };
context.setIconText(notification, 'fa-info-circle', hostile);
assert.equal(notification.children[1].textContent, hostile);

assert.equal(context.window.toggleVersionLock, context.toggleVersionLock);
assert.equal(typeof context.window.chooseTarget, 'function');
const labels = files => Array.from(context.versionLabels(files));
assert.deepEqual(labels([{version:'9'}, {version:'10'}]), ['旧版', '最新版']);
assert.deepEqual(labels([{version:'2'}, {version:'2.0'}]), ['同版本', '同版本']);
assert.deepEqual(labels([{mtime:3}, {mtime:2}]), ['最近修改', '较早修改']);
assert.deepEqual(labels([{version:'1'}, {mtime:2}]), ['需核对', '需核对']);
const attribution = (file, group = {}) => JSON.parse(JSON.stringify(
    context.destinationAttribution(file, group)));
assert.deepEqual(attribution({destination_source:'ai_path', destination_reason:'视频处理工具'}),
    {source:'ai_path', label:'AI 推荐目录', reason:'视频处理工具', fromAI:true});
assert.deepEqual(attribution({destination_source:'ai_relation', destination_reason:'相同产品'}),
    {source:'ai_relation', label:'AI 匹配已有', reason:'相同产品', fromAI:true});
assert.equal(attribution({destination_source:'ai_path'}).reason,
    'AI 根据软件名称和现有目录推荐');
assert.equal(attribution({destination_source:'local_match'}).fromAI, false);
assert.equal(attribution({destination_source:'local_match'}).label, '本地匹配');
assert.equal(attribution({destination_source:'ai_path', chosenTarget:'/out'}).label, '手动选择');
assert.equal(attribution({}, {match_source:'rule'}).source, 'local_match');
assert.equal(attribution({}, {match_source:'ai_relation'}).source, 'ai_relation');
assert.equal(attribution({destination_source:'unknown'}).source, 'default');

const state = vm.runInContext('state', context);
const group = {files: [
    {location:'source', path:'/in/a', filename:'a'},
    {location:'target', path:'/out/a', filename:'a'},
    {location:'target', path:'/out/b', filename:'b', locked:true},
]};
document.getElementById = () => ({value:'/out'});
state.analysisGroups = [group];
state.selectedToKeep.add('0|/in/a');
const plan = context.buildBatchPlan();
assert.equal(plan.toDelete.length, 0);
assert.equal(plan.protectedSkipped[0], 'b');
assert.equal(plan.toTransfer.length, 1);
state.config = {};
state.mode = 'deduplicate';
state.useAI = true;
context.renderGroups = () => {};
const key = context.computeDuplicateGroupCacheKey(group);
state.aiRecommendationsCache = {[key]: {keep_indices:[1]}};
context.applyAIRecommendationsToUI([key]);
assert.equal(group.aiAdvice.keep_indices[0], 1);
assert.equal(state.selectedToKeep.has('0|/out/a'), false);
group.files.reverse();
assert.notEqual(context.computeDuplicateGroupCacheKey(group), key);
async function checkReview() {
    const original = state.analysisGroups;
    const shared = {location:'target', path:'/out/shared', filename:'shared'};
    const other = {location:'target', path:'/out/other', filename:'other'};
    state.analysisGroups = [{files:[shared, other]}];
    assert.throws(() => context.buildBatchPlan(), /至少勾选/);
    state.selectedToKeep.add('0|/out/other');
    assert.deepEqual(Array.from(context.buildBatchPlan().toDelete), ['/out/shared']);
    state.analysisGroups.push({files:[shared, other]});
    state.selectedToKeep.add('1|/out/shared');
    assert.equal(context.buildBatchPlan().toDelete.length, 0);
    state.analysisGroups = original;
    const review = context.buildBatchPlan();
    review.toDelete = Array.from({length: 11}, (_, i) => '/out/old-' + i);
    context.apiCall = async (_, method, {files, sources}) => ({
        source_revisions: Object.fromEntries(sources.map(path => [path, 'source-version'])),
        existing: files, protected: ['/out/old-0'],
        revisions: Object.fromEntries(files.map(path => [path, 'revision']))
    });
    for (const path of ['/in/a', '/out/a', '/out/old-1']) {
        review.scanned.set(path, 'before-sync');
        await assert.rejects(context.reviewDestinations(review), /文件已变化/);
        review.scanned.clear();
    }
    await context.reviewDestinations(review);
    assert.deepEqual(Array.from(review.conflicts), ['/out/a']);
    assert.equal(review.toDelete.length, 10);
    assert.ok(review.protectedSkipped.includes('old-0'));
    assert.ok(context.renderBatchReviewSummary(review).includes('old-10'));
    context.showBatchReviewDialog = async () => ({overwrite: true});
    context.showNotification = () => {};
    context.loadSourceSoftware = async () => {};
    const calls = [];
    context.apiCall = async (url, method, data) => {
        calls.push(url);
        if (url === '/transfer') assert.equal(data.expected_sources['/in/a'], 'source-version');
        for (const path of url === '/transfer' ? ['/out/a'] : data.files) {
            assert.equal(data.expected[path], 'revision');
        }
        return {success: [{}], failed: []};
    };
    await context.executeBatch(review);
    assert.deepEqual(calls, ['/transfer', '/delete']);
    const alerts = [];
    context.showNotification = (_, type) => alerts.push(type);
    state.retentionRules = null;
    assert.equal(await context.saveRetentionRules(), false);
    assert.equal(calls.length, 2);
    state.retentionRules = {global_keep_latest: 2};
    context.apiCall = async () => ({status: 'error', rules: {global_keep_latest: 0}});
    assert.equal(await context.saveRetentionRules(), false);
    assert.equal(state.retentionRules.global_keep_latest, 2);
    assert.deepEqual(alerts, ['error', 'error']);
    const oldGet = document.getElementById;
    const oldCategories = state.categories;
    const oldDirectories = state.directories;
    const oldMode = state.mode;
    const oldGroups = state.analysisGroups;
    const classes = { add() {}, remove() {} };
    const list = { innerHTML: '', classList: classes, querySelectorAll() { return []; } };
    document.getElementById = id => id === 'groups-list' ? list : { classList: classes };
    state.categories = { mac: { name: 'Mac', target_dir: '/out' } };
    state.directories = { mac: [] };
    state.mode = 'analyze';
    state.analysisGroups = [{
        software_name: 'Demo', match_source: 'ai_enhanced', suggested_path: '/out/Video',
        files: [{
            location: 'source', path: '/in/demo.dmg', filename: 'demo.dmg', category: 'mac',
            size: 1024, size_formatted: '1 KB', mtime: 1, version: '1.0',
            recommended_path: '/out/Video', destination_source: 'ai_path',
            destination_reason: '视频处理工具',
        }],
    }];
    context.renderGroups = renderGroupsOriginal;
    context.renderGroups();
    assert.ok(list.innerHTML.includes('destination-attribution is-ai'));
    assert.ok(list.innerHTML.includes('AI 推荐目录'));
    assert.ok(list.innerHTML.includes('视频处理工具'));
    assert.ok(list.innerHTML.includes('<option value="/out/Video" selected>'));
    state.analysisGroups = oldGroups;
    state.mode = oldMode;
    state.directories = oldDirectories;
    state.categories = oldCategories;
    document.getElementById = oldGet;
}
async function checkListRecovery() {
    const panels = new Map();
    document.getElementById = id => {
        if (!panels.has(id)) {
            const flags = new Set();
            panels.set(id, {innerHTML:id, classList:{
                contains: name => flags.has(name),
                add: name => flags.add(name),
                remove: name => flags.delete(name),
                toggle: (name, on) => on ? flags.add(name) : flags.delete(name)
            }});
        }
        return panels.get(id);
    };
    context.updateModeIndicator = () => {};
    const notices = [];
    context.showNotification = text => notices.push(text);
    let calls = 0;
    context.apiCall = async () => { calls++; throw new Error('offline'); };
    const before = state.analysisGroups;
    const pending = context.deduplicateFiles();
    await context.runListRequest(null, '', async () => { calls++; });
    await pending;
    assert.equal(calls, 1);
    assert.equal(state.analysisGroups, before);
    assert.equal(state.isAnalyzing, false);
    assert.equal(panels.get('dedupe-btn').innerHTML, 'dedupe-btn');
    assert.equal(panels.get('groups-list').classList.contains('hidden'), false);
    assert.equal(panels.get('loading-state').classList.contains('hidden'), true);
    assert.match(notices[0], /offline/);
    await context.runListRequest(null, '', async () => { calls++; });
    assert.equal(calls, 2);
}
checkReview().then(checkListRecovery).then(() => console.log('Frontend safety checks passed.'))
    .catch(error => { console.error(error); process.exitCode = 1; });
