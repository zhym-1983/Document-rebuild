const WS_URL = `ws://${location.host}/ws`;
let ws = null;
let currentHTML = "";
let scoreHistory = [];
let reconnectTimer = null;
let settingsOpen = false;
let taskRunning = false;
let currentLang = localStorage.getItem('pdfRebuildLang') || 'zh';

const i18n = {
  zh: {
    appTitle: 'Document Rebuild Agent',
    appSubtitle: 'Intelligent Document Reconstruction Engine',
    uploadTitle: '文档上传',
    uploadFormat: '支持 PDF、DOCX、XLSX、PPTX',
    uploadClickOrDrag: '点击或拖拽文件',
    uploadFileTypes: 'PDF · DOCX · XLSX · PPTX',
    taskRequirements: '处理要求',
    taskRequirementsDesc: '定义文档重构的目标',
    taskDescription: '任务描述',
    taskDescriptionPlaceholder: '例如：将文档转换为结构化的HTML，保留原文的格式和样式...',
    targetLanguage: '目标语言',
    targetLanguageHint: '模型将按目标语言规则转换文本，专业术语保留英文',
    quickTemplates: '快速模板',
    templateBasic: '基础重构',
    templateOptimize: '优化美化',
    templateSensitive: '去除敏感词',
    taskControl: '任务控制',
    taskControlDesc: '启动与管理重构任务',
    startRebuild: '🚀 开始重构',
    pause: '暂停',
    resume: '继续',
    interrupt: '中断',
    realtimeStatus: '实时状态',
    realtimeStatusDesc: '任务执行情况',
    statDocument: '文档',
    statPages: '页数',
    statModel: '模型',
    statCurrentIter: '当前迭代',
    statBestScore: '最佳分数',
    statBestIter: '最佳迭代',
    statElapsed: '耗时',
    overallProgress: '总体进度',
    waitingForTask: '等待任务启动',
    systemReady: '系统就绪，等待任务...',
    skillEvolution: '技能进化',
    skillEvolutionDesc: '智能体能力提升',
    promptEnhancement: '提示词增强',
    cssTemplates: 'CSS模板',
    hardRules: '硬规则',
    strategies: '策略',
    evolutionCount: '进化次数',
    scoreTrend: '分数趋势',
    scoreTrendDesc: '迭代优化效果',
    iterationHistory: '迭代历史',
    iterationHint: '点击行查看对应迭代预览',
    htmlPreview: 'HTML预览',
    previewHint: '实时查看重构结果',
    latestVersion: '最新版本',
    editHTML: '✏️ 编辑',
    refreshTitle: '刷新',
    openNewTabTitle: '新窗口打开',
    executionLogs: '运行日志',
    executionLogsDesc: '查看系统运行状态',
    clearLogsTitle: '清空',
    noHtml: '等待HTML生成...',
    systemConfig: '系统配置',
    llmModel: 'LLM 模型',
    agent: '智能体',
    documentParsing: '文档解析',
    outputSettings: '输出设置',
    selectProvider: '选择提供商',
    ollamaLocal: '本地运行，隐私优先',
    apiInterface: 'OpenAI 兼容接口',
    ollamaServiceUrl: 'Ollama 服务地址',
    ollamaServiceUrlHint: '本地Ollama服务的URL地址',
    modelName: '模型名称',
    temperature: '温度',
    contextLength: '上下文长度',
    platformSelect: '平台选择',
    platformSelectHint: '选择平台后自动填充 URL 和默认模型',
    apiBaseUrl: 'API Base URL',
    apiBaseUrlHint: '选择平台后自动填充，也可手动修改',
    apiKey: 'API Key',
    apiModelName: '模型名称',
    apiModelNameHint: '选择平台后自动填充默认模型，也可手动修改',
    visionModel: '视觉模型（用于图像分析）',
    visionModelPlatform: '视觉模型平台',
    visionModelPlatformHint: '用于图像质量评估的视觉模型',
    visionModelApiKey: '视觉模型 API Key',
    visionModelBaseUrl: '视觉模型 Base URL',
    visionModelBaseUrlHint: '视觉模型API的基础地址',
    visionModelConfig: '视觉模型配置',
    enableVisionModelEval: '启用视觉模型评估（首次迭代使用）',
    visionModelName: '视觉模型名称',
    visionModelNameHint: '如: qwen-vl-plus, gpt-4o, qwen-vl-max',
    visionModelOptimization: '视觉模型优化选项',
    skipVisionDuringIteration: '迭代优化时跳过视觉评估（第2次及以后）',
    skipVisionWhenReuse: '复用技能时跳过视觉评估',
    useFastTextCompare: '使用快速文本比较（不调用LLM评估语义）',
    testVisionModelConnection: '👁 测试视觉模型连接',
    testConnection: '🔗 测试连接',
    iterationSettings: '迭代设置',
    maxIterations: '最大迭代次数',
    maxIterationsHint: '智能体自我优化的最大轮数',
    convergenceThreshold: '收敛阈值',
    convergenceThresholdHint: '达到此分数时停止优化',
    similarityWeights: '相似度权重',
    text: '文本',
    structure: '结构',
    style: '样式',
    advancedOptions: '高级选项',
    pagesPerBatch: '每批处理页数',
    reflectionDepth: '反思深度',
    enableSkillEvolution: '启用技能进化',
    saveIntermediate: '保存中间结果',
    imageProcessing: '图片处理',
    extractImages: '提取图片',
    filterSmallImages: '过滤小图片',
    removeHeaderFooter: '移除页眉页脚图片',
    seamlessImageStitch: '分割图片无缝拼接',
    imageExtractionDPI: '图片提取DPI',
    imageExtractionDPIHint: '影响图片提取清晰度',
    smallImageThreshold: '小图片阈值(px)',
    smallImageThresholdHint: '小于此尺寸的图片将被过滤',
    tableAndLayout: '表格与布局',
    extractTables: '提取表格',
    preserveLayout: '保持原始布局',
    outputFormat: '输出格式',
    outputDirectory: '输出目录',
    saveConfig: '💾 保存配置',
    htmlEditorTitle: '✏️ HTML编辑器',
    insertImage: '🖼 插入图片',
    deleteSelected: '🗑 删除选中',
    undo: '↩️ 撤销',
    save: '💾 保存',
    close: '✖ 关闭',
    htmlEdit: 'HTML编辑',
    idle: '就绪',
    running: '运行中',
    enterFilePath: '请输入文件路径',
    wsConnected: 'WebSocket 连接已建立',
    fileCleared: '文件已清除',
    pauseSent: '暂停请求已发送',
    resumeSent: '继续请求已发送',
    interruptSent: '中断请求已发送',
    taskSettingsSaved: '任务设置已保存',
    configLoaded: '配置已加载到设置面板',
    configSaved: '配置已保存到 config.yaml（下次启动生效）',
    taskInterrupted: '任务已中断',
    noHtmlToPreview: '没有可预览的HTML',
    noPdfEditMode: '未上传PDF，仅编辑HTML模式',
    pdfLoaded: 'PDF原文已加载',
    htmlSavedSuccess: 'HTML保存成功',
    logsCleared: '日志已清空',
    stateIdle: '就绪',
    stateParsing: '解析中',
    stateBuilding: '构建中',
    stateComparing: '比较中',
    stateEvolving: '进化中',
    stateSolidifying: '固化中',
    statePaused: '已暂停',
    stateConverged: '已收敛',
    stateCompleted: '已完成',
    stateInterrupted: '已中断',
    stateError: '错误',
    stateRunning: '运行中',
    progressIdle: '等待任务启动',
    progressParsing: '正在解析文档...',
    progressBuilding: '正在构建HTML...',
    progressComparing: '正在比较评分...',
    progressEvolving: '正在进化技能...',
    progressConverged: '已收敛，准备固化',
    progressSolidifying: '正在固化技能...',
    progressCompleted: '任务完成',
    progressPaused: '已暂停',
    progressInterrupted: '已中断',
    progressError: '发生错误',
    taskRunning: '任务运行中...',
    completed: '已完成',
    error: '错误',
    settings: '设置',
  },
  en: {
    appTitle: 'Document Rebuild Agent',
    appSubtitle: 'Intelligent Document Reconstruction Engine',
    uploadTitle: 'Document Upload',
    uploadFormat: 'Supports PDF, DOCX, XLSX, PPTX',
    uploadClickOrDrag: 'Click or drag files',
    uploadFileTypes: 'PDF · DOCX · XLSX · PPTX',
    taskRequirements: 'Task Requirements',
    taskRequirementsDesc: 'Define document rebuild goals',
    taskDescription: 'Task Description',
    taskDescriptionPlaceholder: 'e.g., Convert document to structured HTML, preserving original format and style...',
    targetLanguage: 'Target Language',
    targetLanguageHint: 'Model will convert text per target language rules, keeping technical terms in English',
    quickTemplates: 'Quick Templates',
    templateBasic: 'Basic Rebuild',
    templateOptimize: 'Optimize & Beautify',
    templateSensitive: 'Remove Sensitive Words',
    taskControl: 'Task Control',
    taskControlDesc: 'Start and manage rebuild tasks',
    startRebuild: '🚀 Start Rebuild',
    pause: 'Pause',
    resume: 'Resume',
    interrupt: 'Interrupt',
    realtimeStatus: 'Real-time Status',
    realtimeStatusDesc: 'Task execution status',
    statDocument: 'Document',
    statPages: 'Pages',
    statModel: 'Model',
    statCurrentIter: 'Current Iter.',
    statBestScore: 'Best Score',
    statBestIter: 'Best Iter.',
    statElapsed: 'Elapsed',
    overallProgress: 'Overall Progress',
    waitingForTask: 'Waiting for task',
    systemReady: 'System ready, waiting for task...',
    skillEvolution: 'Skill Evolution',
    skillEvolutionDesc: 'Agent capability enhancement',
    promptEnhancement: 'Prompt Enhancement',
    cssTemplates: 'CSS Templates',
    hardRules: 'Hard Rules',
    strategies: 'Strategies',
    evolutionCount: 'Evolutions',
    scoreTrend: 'Score Trend',
    scoreTrendDesc: 'Iterative optimization effect',
    iterationHistory: 'Iteration History',
    iterationHint: 'Click row to view iteration preview',
    htmlPreview: 'HTML Preview',
    previewHint: 'View rebuild results in real-time',
    latestVersion: 'Latest Version',
    editHTML: '✏️ Edit',
    refreshTitle: 'Refresh',
    openNewTabTitle: 'Open in New Tab',
    executionLogs: 'Execution Logs',
    executionLogsDesc: 'View system execution status',
    clearLogsTitle: 'Clear',
    noHtml: 'Waiting for HTML generation...',
    systemConfig: 'System Configuration',
    llmModel: 'LLM Model',
    agent: 'Agent',
    documentParsing: 'Document Parsing',
    outputSettings: 'Output Settings',
    selectProvider: 'Select Provider',
    ollamaLocal: 'Local run, privacy first',
    apiInterface: 'OpenAI compatible API',
    ollamaServiceUrl: 'Ollama Service URL',
    ollamaServiceUrlHint: 'URL of local Ollama service',
    modelName: 'Model Name',
    temperature: 'Temperature',
    contextLength: 'Context Length',
    platformSelect: 'Platform Select',
    platformSelectHint: 'Auto-fill URL and default model after selecting platform',
    apiBaseUrl: 'API Base URL',
    apiBaseUrlHint: 'Auto-filled after selecting platform, can also be manually modified',
    apiKey: 'API Key',
    apiModelName: 'Model Name',
    apiModelNameHint: 'Auto-filled default model after selecting platform, can also be manually modified',
    visionModel: 'Vision Model (for image analysis)',
    visionModelPlatform: 'Vision Model Platform',
    visionModelPlatformHint: 'Vision model for image quality assessment',
    visionModelApiKey: 'Vision Model API Key',
    visionModelBaseUrl: 'Vision Model Base URL',
    visionModelBaseUrlHint: 'Base address of vision model API',
    visionModelConfig: 'Vision Model Configuration',
    enableVisionModelEval: 'Enable vision model evaluation (used in first iteration)',
    visionModelName: 'Vision Model Name',
    visionModelNameHint: 'e.g., qwen-vl-plus, gpt-4o, qwen-vl-max',
    visionModelOptimization: 'Vision Model Optimization',
    skipVisionDuringIteration: 'Skip vision evaluation during iteration (2nd iteration and after)',
    skipVisionWhenReuse: 'Skip vision evaluation when reusing skills',
    useFastTextCompare: 'Use fast text comparison (no LLM semantic evaluation)',
    testVisionModelConnection: '👁 Test Vision Model Connection',
    testConnection: '🔗 Test Connection',
    iterationSettings: 'Iteration Settings',
    maxIterations: 'Max Iterations',
    maxIterationsHint: 'Maximum rounds of agent self-optimization',
    convergenceThreshold: 'Convergence Threshold',
    convergenceThresholdHint: 'Stop optimization when this score is reached',
    similarityWeights: 'Similarity Weights',
    text: 'Text',
    structure: 'Structure',
    style: 'Style',
    advancedOptions: 'Advanced Options',
    pagesPerBatch: 'Pages Per Batch',
    reflectionDepth: 'Reflection Depth',
    enableSkillEvolution: 'Enable Skill Evolution',
    saveIntermediate: 'Save Intermediate Results',
    imageProcessing: 'Image Processing',
    extractImages: 'Extract Images',
    filterSmallImages: 'Filter Small Images',
    removeHeaderFooter: 'Remove Header/Footer Images',
    seamlessImageStitch: 'Seamless Image Stitching',
    imageExtractionDPI: 'Image Extraction DPI',
    imageExtractionDPIHint: 'Affects image extraction clarity',
    smallImageThreshold: 'Small Image Threshold (px)',
    smallImageThresholdHint: 'Images smaller than this size will be filtered',
    tableAndLayout: 'Table & Layout',
    extractTables: 'Extract Tables',
    preserveLayout: 'Preserve Layout',
    outputFormat: 'Output Format',
    outputDirectory: 'Output Directory',
    saveConfig: '💾 Save Configuration',
    htmlEditorTitle: '✏️ HTML Editor',
    insertImage: '🖼 Insert Image',
    deleteSelected: '🗑 Delete Selected',
    undo: '↩️ Undo',
    save: '💾 Save',
    close: '✖ Close',
    htmlEdit: 'HTML Edit',
    idle: 'Idle',
    running: 'Running',
    enterFilePath: 'Please enter file path',
    wsConnected: 'WebSocket connection established',
    fileCleared: 'File cleared',
    pauseSent: 'Pause request sent',
    resumeSent: 'Resume request sent',
    interruptSent: 'Interrupt request sent',
    taskSettingsSaved: 'Task settings saved',
    configLoaded: 'Configuration loaded to settings panel',
    configSaved: 'Configuration saved to config.yaml (takes effect on next start)',
    taskInterrupted: 'Task interrupted',
    noHtmlToPreview: 'No HTML to preview',
    noPdfEditMode: 'No PDF loaded, HTML edit only mode',
    pdfLoaded: 'PDF loaded',
    htmlSavedSuccess: 'HTML saved successfully',
    logsCleared: 'Logs cleared',
    stateIdle: 'Idle',
    stateParsing: 'Parsing',
    stateBuilding: 'Building',
    stateComparing: 'Comparing',
    stateEvolving: 'Evolving',
    stateSolidifying: 'Solidifying',
    statePaused: 'Paused',
    stateConverged: 'Converged',
    stateCompleted: 'Completed',
    stateInterrupted: 'Interrupted',
    stateError: 'Error',
    stateRunning: 'Running',
    progressIdle: 'Waiting for task',
    progressParsing: 'Parsing document...',
    progressBuilding: 'Building HTML...',
    progressComparing: 'Comparing scores...',
    progressEvolving: 'Evolving skills...',
    progressConverged: 'Converged, preparing to solidify',
    progressSolidifying: 'Solidifying skills...',
    progressCompleted: 'Task completed',
    progressPaused: 'Paused',
    progressInterrupted: 'Interrupted',
    progressError: 'Error occurred',
    taskRunning: 'Task running...',
    completed: 'Completed',
    error: 'Error',
    settings: 'Settings',
  }
};

function t(key) {
  return i18n[currentLang][key] || i18n['zh'][key] || key;
}

function setLanguage(lang) {
  currentLang = lang;
  localStorage.setItem('pdfRebuildLang', lang);
  const langSelect = document.getElementById('langSelect');
  if (langSelect) langSelect.value = lang;
  updateUITexts();
}

function updateUITexts() {
  const setText = (sel, text) => { const el = document.querySelector(sel); if (el) el.textContent = text; };
  const setHtml = (sel, html) => { const el = document.querySelector(sel); if (el) el.innerHTML = html; };
  const setPlaceholder = (sel, text) => { const el = document.querySelector(sel); if (el) el.placeholder = text; };
  const setTitle = (sel, text) => { const el = document.querySelector(sel); if (el) el.title = text; };

  document.title = t('appTitle');

  setText('.logo-text h1', t('appTitle'));
  setText('.logo-text span', t('appSubtitle'));

  const btnStart = document.getElementById('btnStart');
  if (btnStart) btnStart.textContent = taskRunning ? t('taskRunning') : t('startRebuild');

  const statusText = document.getElementById('statusText');
  if (statusText) {
    const cur = statusText.textContent;
    if (cur === '就绪' || cur === 'Idle') statusText.textContent = t('idle');
  }

  setText('.upload-card .card-head h3', t('uploadTitle'));
  setText('.upload-card .card-head p', t('uploadFormat'));
  setText('.upload-hint strong', t('uploadClickOrDrag'));
  setText('.upload-hint span:last-child', t('uploadFileTypes'));

  setText('.task-card .card-head h3', t('taskRequirements'));
  setText('.task-card .card-head p', t('taskRequirementsDesc'));
  setText('label.task-field-label', t('taskDescription'));
  setPlaceholder('#taskDescription', t('taskDescriptionPlaceholder'));

  const langLabel = document.querySelector('.language-selector .task-field-label');
  if (langLabel) langLabel.textContent = t('targetLanguage');
  const langHint = document.querySelector('.language-selector .field-hint');
  if (langHint) langHint.textContent = t('targetLanguageHint');

  setText('.template-label', t('quickTemplates'));
  document.querySelectorAll('.template-btn').forEach((btn, i) => {
    const keys = ['templateBasic', 'templateOptimize', 'templateSensitive'];
    if (keys[i]) btn.textContent = t(keys[i]);
  });

  setText('.action-card .card-head h3', t('taskControl'));
  setText('.action-card .card-head p', t('taskControlDesc'));

  document.querySelectorAll('.action-controls .ctrl-label').forEach((el, i) => {
    const keys = ['pause', 'resume', 'interrupt'];
    if (keys[i]) el.textContent = t(keys[i]);
  });

  setText('.status-card .card-head h3', t('realtimeStatus'));
  setText('.status-card .card-head p', t('realtimeStatusDesc'));

  const statLabels = document.querySelectorAll('.stats-grid .stat-label');
  const statKeys = ['statDocument', 'statPages', 'statModel', 'statCurrentIter', 'statBestScore', 'statBestIter', 'statElapsed'];
  statLabels.forEach((el, i) => { if (statKeys[i]) el.textContent = t(statKeys[i]); });

  const progressHeader = document.querySelector('.progress-header span:first-child');
  if (progressHeader) progressHeader.textContent = t('overallProgress');

  const substate = document.getElementById('progressSubstate');
  if (substate && (substate.textContent === '等待任务启动' || substate.textContent === 'Waiting for task')) {
    substate.textContent = t('waitingForTask');
  }

  const statusLog = document.querySelector('#statusLogContainer .log-entry');
  if (statusLog && (statusLog.textContent === '系统就绪，等待任务...' || statusLog.textContent === 'System ready, waiting for task...')) {
    statusLog.textContent = t('systemReady');
  }

  setText('.evolution-card .card-head h3', t('skillEvolution'));
  setText('.evolution-card .card-head p', t('skillEvolutionDesc'));

  const evoLabels = document.querySelectorAll('.evolution-grid .evo-label');
  const evoKeys = ['promptEnhancement', 'cssTemplates', 'hardRules', 'strategies', 'evolutionCount'];
  evoLabels.forEach((el, i) => { if (evoKeys[i]) el.textContent = t(evoKeys[i]); });

  setText('.chart-card .card-head h3', t('scoreTrend'));
  setText('.chart-card .card-head p', t('scoreTrendDesc'));

  setText('.history-card .card-head h3', t('iterationHistory'));
  setText('.history-card .card-head p', t('iterationHint'));

  const thKeys = ['#', t('score'), t('text'), t('structure'), t('style'), t('statElapsed')];
  document.querySelectorAll('.history-table thead th').forEach((th, i) => { if (i > 0 && thKeys[i]) th.textContent = thKeys[i]; });

  setText('.preview-card .card-head h3', t('htmlPreview'));
  setText('.preview-card .card-head p', t('previewHint'));

  const iterSelect = document.getElementById('previewIterSelect');
  if (iterSelect && iterSelect.options[0]) iterSelect.options[0].textContent = t('latestVersion');

  const previewBtns = document.querySelectorAll('.preview-card .card-actions .btn');
  if (previewBtns[0]) setTitle('.preview-card .card-actions .btn-icon-only:first-of-type', t('refreshTitle'));
  if (previewBtns[1]) setTitle('.preview-card .card-actions .btn-icon-only:nth-of-type(2)', t('openNewTabTitle'));
  if (previewBtns[2]) previewBtns[2].textContent = t('editHTML');

  const previewEmpty = document.querySelector('#previewEmpty div:last-child');
  if (previewEmpty) previewEmpty.textContent = t('noHtml');

  setText('.logs-card .card-head h3', t('executionLogs'));
  setText('.logs-card .card-head p', t('executionLogsDesc'));
  setTitle('.logs-card .btn-icon-only', t('clearLogsTitle'));

  if (document.getElementById('settingsPanel')) {
    setText('#settingsPanel .panel-header h2', t('systemConfig'));

    const navTexts = [t('llmModel'), t('agent'), t('documentParsing'), t('outputSettings')];
    document.querySelectorAll('.settings-nav .nav-item span:last-child').forEach((el, i) => {
      if (navTexts[i]) el.textContent = navTexts[i];
    });

    const sectionH3s = document.querySelectorAll('#settingsPanel .form-section-title h3');
    const sectionKeys = ['selectProvider', 'visionModel', 'visionModelConfig', 'visionModelOptimization',
                         'iterationSettings', 'similarityWeights', 'advancedOptions', 'imageProcessing',
                         'tableAndLayout', 'outputDirectory'];
    sectionH3s.forEach((el, i) => { if (sectionKeys[i]) el.textContent = t(sectionKeys[i]); });

    const providerDescs = document.querySelectorAll('.provider-desc');
    if (providerDescs[0]) providerDescs[0].textContent = t('ollamaLocal');
    if (providerDescs[1]) providerDescs[1].textContent = t('apiInterface');

    const ollamaLabels = document.querySelectorAll('#ollamaConfigSection label');
    const ollamaKeys = ['ollamaServiceUrl', 'modelName', 'temperature', 'contextLength'];
    ollamaLabels.forEach((el, i) => { if (ollamaKeys[i]) el.textContent = t(ollamaKeys[i]); });

    const ollamaHints = document.querySelectorAll('#ollamaConfigSection .field-hint');
    if (ollamaHints[0]) ollamaHints[0].textContent = t('ollamaServiceUrlHint');

    const apiLabels = document.querySelectorAll('#apiConfigSection label');
    const apiKeys = ['platformSelect', 'apiBaseUrl', 'apiKey', 'apiModelName', 'temperature', 'maxTokens'];
    apiLabels.forEach((el, i) => { if (apiKeys[i]) el.textContent = t(apiKeys[i]); });

    const apiHints = document.querySelectorAll('#apiConfigSection .field-hint');
    if (apiHints[0]) apiHints[0].textContent = t('platformSelectHint');
    if (apiHints[1]) apiHints[1].textContent = t('apiBaseUrlHint');
    if (apiHints[2]) apiHints[2].textContent = t('apiModelNameHint');

    setText('#btnTestConn span', t('testConnection'));
    setText('#btnTestVisionConn span', t('testVisionModelConnection'));

    const visionLabels = [];
    document.querySelectorAll('#tab-llm .form-group > label').forEach(el => visionLabels.push(el));
    const visionLabelKeys = [];
    document.querySelectorAll('#tab-llm .form-group > label').forEach((el, i) => {
      const txt = el.textContent.trim();
      if (txt === '视觉模型平台' || txt === 'Vision Model Platform') el.textContent = t('visionModelPlatform');
      else if (txt === '视觉模型 API Key' || txt === 'Vision Model API Key') el.textContent = t('visionModelApiKey');
      else if (txt === '视觉模型 Base URL' || txt === 'Vision Model Base URL') el.textContent = t('visionModelBaseUrl');
      else if (txt === '视觉模型名称' || txt === 'Vision Model Name') el.textContent = t('visionModelName');
      else if (txt === 'Temperature') { /* keep as is */ }
      else if (txt === 'Max Tokens') { /* keep as is */ }
    });

    const visionHints = document.querySelectorAll('#tab-llm .field-hint');
    const visionHintTexts = [
      { zh: '用于图像质量评估的视觉模型', en: 'Vision model for image quality assessment', key: 'visionModelPlatformHint' },
      { zh: '视觉模型API的基础地址', en: 'Base address of vision model API', key: 'visionModelBaseUrlHint' },
      { zh: '如: qwen-vl-plus, gpt-4o, qwen-vl-max', en: 'e.g., qwen-vl-plus, gpt-4o, qwen-vl-max', key: 'visionModelNameHint' },
    ];
    visionHints.forEach(hint => {
      const txt = hint.textContent.trim();
      for (const h of visionHintTexts) {
        if (txt === h.zh || txt === h.en) { hint.textContent = t(h.key); break; }
      }
    });

    const visionCheckboxSpans = document.querySelectorAll('#tab-llm .checkbox-item span');
    visionCheckboxSpans.forEach(span => {
      const txt = span.textContent.trim();
      if (txt === '启用视觉模型评估（首次迭代使用）' || txt === 'Enable vision model evaluation (used in first iteration)')
        span.textContent = t('enableVisionModelEval');
      else if (txt.includes('迭代优化时跳过视觉评估') || txt.includes('Skip vision evaluation during iteration'))
        span.textContent = t('skipVisionDuringIteration');
      else if (txt.includes('复用技能时跳过视觉评估') || txt.includes('Skip vision evaluation when reusing skills'))
        span.textContent = t('skipVisionWhenReuse');
      else if (txt.includes('使用快速文本比较') || txt.includes('Use fast text comparison'))
        span.textContent = t('useFastTextCompare');
    });

    const agentLabels = document.querySelectorAll('#tab-agent label');
    const agentLabelKeys = ['maxIterations', 'convergenceThreshold', 'text', 'structure', 'style', 'pagesPerBatch', 'reflectionDepth'];
    agentLabels.forEach((el, i) => { if (agentLabelKeys[i]) el.textContent = t(agentLabelKeys[i]); });

    const agentHints = document.querySelectorAll('#tab-agent .field-hint');
    const agentHintKeys = ['maxIterationsHint', 'convergenceThresholdHint'];
    agentHints.forEach((el, i) => { if (agentHintKeys[i]) el.textContent = t(agentHintKeys[i]); });

    const agentCheckboxSpans = document.querySelectorAll('#tab-agent .checkbox-item span');
    agentCheckboxSpans.forEach(span => {
      const txt = span.textContent.trim();
      if (txt === '启用技能进化' || txt === 'Enable Skill Evolution') span.textContent = t('enableSkillEvolution');
      else if (txt === '保存中间结果' || txt === 'Save Intermediate Results') span.textContent = t('saveIntermediate');
    });

    const docCheckboxSpans = document.querySelectorAll('#tab-document .checkbox-item span');
    const docCheckKeys = ['extractImages', 'filterSmallImages', 'removeHeaderFooter', 'seamlessImageStitch', 'extractTables', 'preserveLayout'];
    docCheckboxSpans.forEach((el, i) => { if (docCheckKeys[i]) el.textContent = t(docCheckKeys[i]); });

    const docLabels = document.querySelectorAll('#tab-document label');
    const docLabelKeys = ['imageExtractionDPI', 'smallImageThreshold'];
    let docLabelIdx = 0;
    docLabels.forEach(el => {
      const txt = el.textContent.trim();
      if (txt === '图片提取DPI' || txt === 'Image Extraction DPI') el.textContent = t('imageExtractionDPI');
      else if (txt === '小图片阈值(px)' || txt === 'Small Image Threshold (px)') el.textContent = t('smallImageThreshold');
    });

    const docHints = document.querySelectorAll('#tab-document .field-hint');
    const docHintKeys = ['imageExtractionDPIHint', 'smallImageThresholdHint'];
    docHints.forEach((el, i) => { if (docHintKeys[i]) el.textContent = t(docHintKeys[i]); });

    const outputLabels = document.querySelectorAll('#tab-output label');
    const outputKeys = ['outputFormat', 'outputDirectory'];
    outputLabels.forEach((el, i) => { if (outputKeys[i]) el.textContent = t(outputKeys[i]); });

    setText('.settings-footer .btn-primary', t('saveConfig'));
  }

  const editorTitle = document.querySelector('.editor-title');
  if (editorTitle) editorTitle.textContent = t('htmlEditorTitle');

  const editorBtns = document.querySelectorAll('.editor-toolbar-buttons .btn-sm');
  const editorBtnKeys = ['insertImage', 'deleteSelected', 'undo', 'save', 'close'];
  editorBtns.forEach((btn, i) => { if (editorBtnKeys[i]) btn.textContent = t(editorBtnKeys[i]); });

  const htmlToolbar = document.querySelector('.html-toolbar span');
  if (htmlToolbar) htmlToolbar.textContent = t('htmlEdit');
}

const API_PLATFORMS = {
  minimax: { name: "MiniMax", base_url: "https://api.minimax.chat/v1", model: "MiniMax-M2.7-highspeed", max_tokens: 16384 },
  deepseek: { name: "DeepSeek", base_url: "https://api.deepseek.com/v1", model: "deepseek-chat", max_tokens: 16384 },
  openai: { name: "OpenAI", base_url: "https://api.openai.com/v1", model: "gpt-4o", max_tokens: 16384 },
  bailian: { name: "百炼 (DashScope)", base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1", model: "qwen-plus", max_tokens: 16384 },
  moonshot: { name: "Moonshot", base_url: "https://api.moonshot.cn/v1", model: "moonshot-v1-128k", max_tokens: 16384 },
  zhipu: { name: "智谱 (GLM)", base_url: "https://open.bigmodel.cn/api/paas/v4", model: "glm-4-plus", max_tokens: 16384 },
  qwen: { name: "通义千问", base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1", model: "qwen-max", max_tokens: 16384 },
  siliconflow: { name: "SiliconFlow", base_url: "https://api.siliconflow.cn/v1", model: "Qwen/Qwen2.5-72B-Instruct", max_tokens: 16384 },
};

const VISION_PLATFORMS = {
  bailian: { name: "百炼 (DashScope)", base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1", model: "qwen-vl-plus", max_tokens: 4096 },
  openai: { name: "OpenAI", base_url: "https://api.openai.com/v1", model: "gpt-4o", max_tokens: 4096 },
  qwen_vl_max: { name: "Qwen-VL-Max (百炼)", base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1", model: "qwen-vl-max", max_tokens: 4096 },
  qwen3_6_plus: { name: "Qwen3.6-Plus (百炼) - 推荐", base_url: "https://dashscope.aliyuncs.com/compatible-mode/v1", model: "qwen3.6-plus", max_tokens: 4096 },
};

function onVisionPlatformChange() {
  const platform = document.getElementById("cfgVisionPlatform").value;
  if (platform !== "custom" && VISION_PLATFORMS[platform]) {
    const p = VISION_PLATFORMS[platform];
    document.getElementById("cfgVisionBaseUrl").value = p.base_url;
    document.getElementById("cfgVisionModel").value = p.model;
    document.getElementById("cfgVisionMaxTokens").value = p.max_tokens;
  }
}

function onPlatformChange() {
  const platform = document.getElementById("cfgApiPlatform").value;
  if (platform !== "custom" && API_PLATFORMS[platform]) {
    const p = API_PLATFORMS[platform];
    document.getElementById("cfgApiBaseUrl").value = p.base_url;
    document.getElementById("cfgApiModel").value = p.model;
    document.getElementById("cfgApiMaxTokens").value = p.max_tokens;
  }
}

function detectPlatformFromUrl(url) {
  if (!url) return "custom";
  const lower = url.toLowerCase();
  if (lower.includes("minimax")) return "minimax";
  if (lower.includes("deepseek")) return "deepseek";
  if (lower.includes("openai.com")) return "openai";
  if (lower.includes("dashscope") || lower.includes("aliyuncs")) {
    return lower.includes("compatible-mode") ? "bailian" : "qwen";
  }
  if (lower.includes("moonshot")) return "moonshot";
  if (lower.includes("bigmodel") || lower.includes("zhipu")) return "zhipu";
  if (lower.includes("siliconflow")) return "siliconflow";
  return "custom";
}

function connectWS() {
  if (ws && ws.readyState === WebSocket.OPEN) return;

  ws = new WebSocket(WS_URL);

  ws.onopen = () => {
    addLog(t('wsConnected'), "info");
    if (reconnectTimer) {
      clearTimeout(reconnectTimer);
      reconnectTimer = null;
    }
  };

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      updateUI(data);
    } catch (e) {
      console.error("WS parse error:", e);
    }
  };

  ws.onclose = () => {
    console.log("WebSocket 连接断开，5秒后重连...");
    if (reconnectTimer) {
      clearTimeout(reconnectTimer);
    }
    reconnectTimer = setTimeout(connectWS, 5000);
  };

  ws.onerror = () => {
    console.log("WebSocket 连接错误");
    // onclose会在onerror之后触发，不需要在这里重连
  };
}

function sendWSAction(action) {
  if (ws && ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ action }));
  }
}

async function startAgent() {
  const filePath = document.getElementById("filePath").value.trim();
  if (!filePath) {
    addLog(t('enterFilePath'), "warning");
    return;
  }

  const btnStart = document.getElementById("btnStart");
  if (btnStart.disabled || taskRunning) return;
  taskRunning = true;
  btnStart.disabled = true;
  btnStart.textContent = t('taskRunning');

  const taskDescription = document.getElementById("taskDescription").value.trim();
  const targetLanguage = document.getElementById("targetLanguage").value;

  const taskConfig = {
    agent: {
      max_iterations: parseInt(document.getElementById("cfgMaxIter").value) || 3,
      convergence_threshold: parseFloat(document.getElementById("cfgThreshold").value) || 0.92,
      similarity_weights: {
        text: parseFloat(document.getElementById("cfgTextWeight").value) || 0.4,
        structure: parseFloat(document.getElementById("cfgStructWeight").value) || 0.3,
        style: parseFloat(document.getElementById("cfgStyleWeight").value) || 0.3,
      },
      page_chunk_size: parseInt(document.getElementById("cfgChunkSize").value) || 3,
      reflection_depth: parseInt(document.getElementById("cfgReflectDepth").value) || 2,
      skill_evolution_enabled: document.getElementById("cfgSkillEvolution").checked,
      use_hybrid_mode: document.getElementById("cfgUseHybridMode")?.checked ?? true,
    },
    document: {
      extract_images: document.getElementById("cfgExtractImages").checked,
      extract_tables: document.getElementById("cfgExtractTables").checked,
      preserve_layout: document.getElementById("cfgPreserveLayout").checked,
      image_dpi: parseInt(document.getElementById("cfgImageDPI").value) || 150,
      filter_small_images: document.getElementById("cfgFilterSmallImages").checked,
      remove_header_footer_images: document.getElementById("cfgRemoveHeaderFooter").checked,
      seamless_image_stitch: document.getElementById("cfgSeamlessStitch").checked,
      min_image_size: parseInt(document.getElementById("cfgMinImageSize").value) || 50,
    },
    multi_vision: {
      api_key: document.getElementById("cfgVisionApiKey").value.trim(),
      base_url: document.getElementById("cfgVisionBaseUrl").value.trim() || "https://dashscope.aliyuncs.com/compatible-mode/v1",
      model: document.getElementById("cfgVisionModel").value.trim() || "qwen3.6-plus",
      max_tokens: parseInt(document.getElementById("cfgVisionMaxTokens").value) || 4096,
      temperature: parseFloat(document.getElementById("cfgVisionTemp").value) || 0.1,
      skip_during_iterations: document.getElementById("cfgSkipVisionIterations").checked,
      skip_during_single_iteration: document.getElementById("cfgSkipVisionSingle").checked,
      skip_semantic_llm: document.getElementById("cfgSkipSemanticLLM").checked,
    },
    output: {
      format: document.getElementById("cfgOutputFormat").value || "html",
      dir: document.getElementById("cfgOutputDir").value || "output",
    },
  };

  console.log("Starting task with taskConfig:", JSON.stringify(taskConfig, null, 2));
  try {
    const resp = await fetch("/api/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        pdf_path: filePath,
        task_description: taskDescription,
        target_language: targetLanguage,
        task_config: taskConfig,
      })
    });
    const data = await resp.json();
    if (resp.ok) {
      addLog(`任务已启动: ${filePath}`, "success");
      addLog(`迭代优化模式`, "info");
    } else {
      taskRunning = false;
      btnStart.disabled = false;
      btnStart.textContent = "开始重构";
      addLog(`启动失败: ${data.detail}`, "error");
    }
  } catch (e) {
    taskRunning = false;
    btnStart.disabled = false;
    btnStart.textContent = "开始重构";
    addLog(`请求失败: ${e.message}`, "error");
  }
}

async function uploadFile(input) {
  if (!input.files.length) return;
  const file = input.files[0];
  const formData = new FormData();
  formData.append("file", file);

  try {
    const resp = await fetch("/api/upload", { method: "POST", body: formData });
    const data = await resp.json();
    if (resp.ok) {
      document.getElementById("filePath").value = data.path;
      document.getElementById("fileName").textContent = data.filename;
      document.getElementById("fileMeta").textContent = formatBytes(data.size || 0);
      document.getElementById("uploadZone").style.display = "none";
      document.getElementById("fileInfo").style.display = "flex";
      window.currentPdfPath = data.path;
      addLog(`文件已上传: ${data.filename}`, "success");
    } else {
      addLog(`上传失败: ${data.detail}`, "error");
    }
  } catch (e) {
    addLog(`上传失败: ${e.message}`, "error");
  }
}

function clearFile() {
  document.getElementById("filePath").value = "";
  document.getElementById("fileName").textContent = "-";
  document.getElementById("fileMeta").textContent = "-";
  document.getElementById("uploadZone").style.display = "block";
  document.getElementById("fileInfo").style.display = "none";
  document.getElementById("fileUpload").value = "";
  addLog(t('fileCleared'), "info");
}

function pauseAgent() { sendWSAction("pause"); addLog(t('pauseSent'), "warning"); updateButtons("paused"); }
function resumeAgent() { sendWSAction("resume"); addLog(t('resumeSent'), "info"); updateButtons("running"); }
function interruptAgent() { sendWSAction("interrupt"); addLog(t('interruptSent'), "error"); updateButtons("idle"); }

/* ===== Settings Panel ===== */
function toggleSettingsPanel() {
  settingsOpen = !settingsOpen;
  const panel = document.getElementById("settingsPanel");
  const overlay = document.getElementById("settingsOverlay");

  if (settingsOpen) {
    panel.classList.add("open");
    overlay.classList.add("active");
    loadConfigToUI();
  } else {
    panel.classList.remove("open");
    overlay.classList.remove("active");
  }
}

function toggleTaskSettings() {
  const overlay = document.getElementById("taskSettingsOverlay");
  const drawer = document.getElementById("taskSettingsDrawer");
  
  if (overlay.classList.contains("active")) {
    overlay.classList.remove("active");
    drawer.classList.remove("open");
  } else {
    overlay.classList.add("active");
    drawer.classList.add("open");
  }
}

function saveTaskSettings() {
  addLog(t('taskSettingsSaved'), "info");
  toggleTaskSettings();
}

function switchSettingsTab(tabId, btnEl) {
  document.querySelectorAll(".tab-content").forEach(el => el.classList.remove("active"));
  document.querySelectorAll(".settings-nav .nav-item").forEach(el => el.classList.remove("active"));
  document.getElementById("tab-" + tabId).classList.add("active");
  btnEl.classList.add("active");
}

function onProviderChange() {
  const isOllama = document.getElementById("providerOllama").checked;
  const isApi = document.getElementById("providerApi").checked;
  document.getElementById("ollamaConfigSection").style.display = isOllama ? "block" : "none";
  document.getElementById("apiConfigSection").style.display = isApi ? "block" : "none";
}

async function loadConfigToUI() {
  try {
    const resp = await fetch("/api/config");
    const cfg = await resp.json();

    const llm = cfg.llm || {};
    if (llm.provider === "api") {
      document.getElementById("providerApi").checked = true;
    } else {
      document.getElementById("providerOllama").checked = true;
    }

    const ollama = llm.ollama || {};
    document.getElementById("cfgOllamaUrl").value = ollama.base_url || "http://localhost:11434";
    document.getElementById("cfgOllamaModel").value = ollama.model || "";
    document.getElementById("cfgOllamaTemp").value = ollama.temperature ?? 0.3;
    document.getElementById("cfgOllamaCtx").value = ollama.num_ctx ?? 32768;

    const api = llm.api || {};
    document.getElementById("cfgApiBaseUrl").value = api.base_url || "https://api.minimax.chat/v1";
    document.getElementById("cfgApiKey").value = api.api_key || "";
    document.getElementById("cfgApiModel").value = api.model || "MiniMax-M2.1";
    document.getElementById("cfgApiTemp").value = api.temperature ?? 0.3;
    document.getElementById("cfgApiMaxTokens").value = api.max_tokens ?? 8192;
    document.getElementById("cfgApiPlatform").value = detectPlatformFromUrl(api.base_url || "");

    const agent = cfg.agent || {};
    document.getElementById("cfgMaxIter").value = agent.max_iterations ?? 3;
    document.getElementById("cfgThreshold").value = agent.convergence_threshold ?? 0.92;

    const weights = agent.similarity_weights || {};
    document.getElementById("cfgTextWeight").value = weights.text ?? 0.4;
    document.getElementById("cfgStructWeight").value = weights.structure ?? 0.3;
    document.getElementById("cfgStyleWeight").value = weights.style ?? 0.3;

    document.getElementById("cfgChunkSize").value = agent.page_chunk_size ?? 3;
    document.getElementById("cfgReflectDepth").value = agent.reflection_depth ?? 2;
    document.getElementById("cfgUseHybridMode").checked = agent.use_hybrid_mode !== false;
    document.getElementById("cfgSkillEvolution").checked = agent.skill_evolution_enabled !== false;
    document.getElementById("cfgSaveIntermediate").checked = cfg.output?.save_intermediate !== false;

    const docConfig = cfg.document || cfg.pdf || {};
    document.getElementById("cfgExtractImages").checked = docConfig.extract_images !== false;
    document.getElementById("cfgExtractTables").checked = docConfig.extract_tables !== false;
    document.getElementById("cfgPreserveLayout").checked = docConfig.preserve_layout !== false;
    document.getElementById("cfgImageDPI").value = docConfig.image_dpi ?? 150;
    document.getElementById("cfgFilterSmallImages").checked = docConfig.filter_small_images !== false;
    document.getElementById("cfgRemoveHeaderFooter").checked = docConfig.remove_header_footer_images !== false;
    document.getElementById("cfgSeamlessStitch").checked = docConfig.seamless_image_stitch !== false;
    document.getElementById("cfgMinImageSize").value = docConfig.min_image_size ?? 50;
    document.getElementById("cfgOutputDir").value = cfg.output?.dir || "output";
    document.getElementById("cfgOutputFormat").value = cfg.output?.format || "html";

    const agentConfig = cfg.agent || {};
    document.getElementById("cfgUseHybridMode").checked = agentConfig.use_hybrid_mode !== false;

    const multiVision = cfg.multi_vision || {};
    document.getElementById("cfgVisionApiKey").value = multiVision.api_key || "";
    document.getElementById("cfgVisionBaseUrl").value = multiVision.base_url || "https://dashscope.aliyuncs.com/compatible-mode/v1";
    document.getElementById("cfgVisionModel").value = multiVision.model || "qwen3.6-plus";
    document.getElementById("cfgVisionTemp").value = multiVision.temperature ?? 0.1;
    document.getElementById("cfgVisionMaxTokens").value = multiVision.max_tokens ?? 4096;
    document.getElementById("cfgSkipVisionIterations").checked = multiVision.skip_during_iterations !== false;
    document.getElementById("cfgSkipVisionSingle").checked = multiVision.skip_during_single_iteration !== false;
    document.getElementById("cfgSkipSemanticLLM").checked = multiVision.skip_semantic_llm !== false;

    const visionModel = multiVision.model || "";
    let visionPlatform = detectPlatformFromUrl(multiVision.base_url || "");
    for (const [key, val] of Object.entries(VISION_PLATFORMS)) {
      if (val.model === visionModel) {
        visionPlatform = key;
        break;
      }
    }
    document.getElementById("cfgVisionPlatform").value = visionPlatform;

    onProviderChange();

    addLog(t('configLoaded'), "info");
  } catch (e) {
    addLog(`加载配置失败: ${e.message}`, "error");
  }
}

async function saveAllConfig() {
  const provider = document.getElementById("providerOllama").checked ? "ollama" : "api";

  const config = {
    llm: {
      provider: provider,
      ollama: {
        base_url: document.getElementById("cfgOllamaUrl").value.trim() || "http://localhost:11434",
        model: document.getElementById("cfgOllamaModel").value.trim(),
        temperature: parseFloat(document.getElementById("cfgOllamaTemp").value) || 0.3,
        num_ctx: parseInt(document.getElementById("cfgOllamaCtx").value) || 32768,
      },
      api: {
        base_url: document.getElementById("cfgApiBaseUrl").value.trim() || "https://api.minimax.chat/v1",
        api_key: document.getElementById("cfgApiKey").value.trim(),
        model: document.getElementById("cfgApiModel").value.trim() || "MiniMax-M2.1",
        temperature: parseFloat(document.getElementById("cfgApiTemp").value) || 0.3,
        max_tokens: parseInt(document.getElementById("cfgApiMaxTokens").value) || 8192,
      },
    },
    agent: {
      max_iterations: parseInt(document.getElementById("cfgMaxIter").value) || 3,
      convergence_threshold: parseFloat(document.getElementById("cfgThreshold").value) || 0.92,
      similarity_weights: {
        text: parseFloat(document.getElementById("cfgTextWeight").value) || 0.4,
        structure: parseFloat(document.getElementById("cfgStructWeight").value) || 0.3,
        style: parseFloat(document.getElementById("cfgStyleWeight").value) || 0.3,
      },
      page_chunk_size: parseInt(document.getElementById("cfgChunkSize").value) || 3,
      reflection_depth: parseInt(document.getElementById("cfgReflectDepth").value) || 2,
      skill_evolution_enabled: document.getElementById("cfgSkillEvolution").checked,
      use_hybrid_mode: document.getElementById("cfgUseHybridMode").checked,
    },
    document: {
      extract_images: document.getElementById("cfgExtractImages").checked,
      extract_tables: document.getElementById("cfgExtractTables").checked,
      preserve_layout: document.getElementById("cfgPreserveLayout").checked,
      image_dpi: parseInt(document.getElementById("cfgImageDPI").value) || 150,
      filter_small_images: document.getElementById("cfgFilterSmallImages").checked,
      remove_header_footer_images: document.getElementById("cfgRemoveHeaderFooter").checked,
      seamless_image_stitch: document.getElementById("cfgSeamlessStitch").checked,
      min_image_size: parseInt(document.getElementById("cfgMinImageSize").value) || 50,
    },
    pdf: {
      extract_images: document.getElementById("cfgExtractImages").checked,
      extract_tables: document.getElementById("cfgExtractTables").checked,
      preserve_layout: document.getElementById("cfgPreserveLayout").checked,
      image_dpi: parseInt(document.getElementById("cfgImageDPI").value) || 150,
      filter_small_images: document.getElementById("cfgFilterSmallImages").checked,
      remove_header_footer_images: document.getElementById("cfgRemoveHeaderFooter").checked,
      seamless_image_stitch: document.getElementById("cfgSeamlessStitch").checked,
      min_image_size: parseInt(document.getElementById("cfgMinImageSize").value) || 50,
    },
    output: {
      dir: document.getElementById("cfgOutputDir").value.trim() || "output",
      save_intermediate: document.getElementById("cfgSaveIntermediate").checked,
    },
    multi_vision: {
      enabled: true,
      api_key: document.getElementById("cfgVisionApiKey").value.trim(),
      base_url: document.getElementById("cfgVisionBaseUrl").value.trim() || "https://dashscope.aliyuncs.com/compatible-mode/v1",
      model: document.getElementById("cfgVisionModel").value.trim() || "qwen3.6-plus",
      max_tokens: parseInt(document.getElementById("cfgVisionMaxTokens").value) || 4096,
      temperature: parseFloat(document.getElementById("cfgVisionTemp").value) || 0.1,
      skip_during_iterations: document.getElementById("cfgSkipVisionIterations").checked,
      skip_during_single_iteration: document.getElementById("cfgSkipVisionSingle").checked,
      skip_semantic_llm: document.getElementById("cfgSkipSemanticLLM").checked,
    },
    output: {
      format: document.getElementById("cfgOutputFormat").value || "html",
      dir: document.getElementById("cfgOutputDir").value || "output",
      save_intermediate: true,
    },
    web: {
      host: "0.0.0.0",
      port: parseInt(window.location.port) || 8767,
    },
  };

  const statusEl = document.getElementById("saveStatus");
  statusEl.className = "save-status";
  statusEl.textContent = "保存中...";

  try {
    const resp = await fetch("/api/config", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(config),
    });
    const result = await resp.json();
    if (resp.ok && result.status === "updated") {
      statusEl.textContent = "✅ 配置保存成功！重启服务后生效";
      statusEl.className = "save-status success";
      addLog(t('configSaved'), "success");
    } else {
      statusEl.textContent = "❌ 保存失败";
      statusEl.className = "save-status error";
      addLog(`配置保存失败: ${result.detail || "未知错误"}`, "error");
    }
  } catch (e) {
    statusEl.textContent = `❌ 错误: ${e.message}`;
    statusEl.className = "save-status error";
    addLog(`配置保存异常: ${e.message}`, "error");
  }

  setTimeout(() => { statusEl.textContent = ""; }, 5000);
}

async function testConnection() {
  const provider = document.getElementById("providerOllama").checked ? "ollama" : "api";
  const btn = document.getElementById("btnTestConn");
  const resultEl = document.getElementById("testResult");

  btn.disabled = true;
  btn.innerHTML = '<span class="btn-icon">⏳</span>测试中...';
  resultEl.className = "test-result show";
  resultEl.innerHTML = "<em>正在连接...</em>";

  let testBody = { provider };

  if (provider === "ollama") {
    testBody.base_url = document.getElementById("cfgOllamaUrl").value.trim() || "http://localhost:11434";
    testBody.model = document.getElementById("cfgOllamaModel").value.trim();
  } else {
    testBody.base_url = document.getElementById("cfgApiBaseUrl").value.trim();
    testBody.api_key = document.getElementById("cfgApiKey").value.trim();
    testBody.model = document.getElementById("cfgApiModel").value.trim();
  }

  try {
    const resp = await fetch("/api/config/test-connection", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(testBody),
    });
    const data = await resp.json();

    if (data.success) {
      let html = `<strong>✅ 连接成功！</strong><br>`;
      html += `提供商: <b>${data.provider}</b> | 测试模型: <code>${data.test_model || "-"}</code><br>`;
      if (data.response_preview) {
        html += `<div class="test-model-info">回复预览: "${escapeHtml(data.response_preview)}"</div>`;
      }
      if (data.models && data.models.length > 0) {
        html += `<div class="test-model-info">可用模型 (${data.models.length}个): ${data.models.slice(0, 8).map(m => `<code>${m}</code>`).join(", ")}${data.models.length > 8 ? "..." : ""}</div>`;
      }
      if (data.has_requested_model === false) {
        html += `<div class="test-model-info" style="color:var(--warning)">⚠ 指定的模型未在本地找到，将使用默认模型测试</div>`;
      }
      resultEl.className = "test-result show success";
      resultEl.innerHTML = html;
      addLog(`${provider.toUpperCase()} 连接测试成功: ${data.test_model}`, "success");
    } else {
      resultEl.className = "test-result show error";
      resultEl.innerHTML = `<strong>❌ 连接失败</strong><br>${escapeHtml(data.error)}`;
      addLog(`${provider.toUpperCase()} 连接测试失败: ${data.error}`, "error");
    }
  } catch (e) {
    resultEl.className = "test-result show error";
    resultEl.innerHTML = `<strong>❌ 请求异常</strong>${escapeHtml(e.message)}`;
    addLog(`连接测试异常: ${e.message}`, "error");
  }

  btn.disabled = false;
  btn.innerHTML = '<span class="btn-icon">🔗</span>测试连接';
}

async function testVisionConnection() {
  const btn = document.getElementById("btnTestVisionConn");
  const resultEl = document.getElementById("visionTestResult");

  btn.disabled = true;
  btn.innerHTML = '<span class="btn-icon">⏳</span>测试中...';
  resultEl.className = "test-result show";
  resultEl.innerHTML = "<em>正在连接...</em>";

  const testBody = {
    provider: "vision",
    base_url: document.getElementById("cfgVisionBaseUrl").value.trim(),
    api_key: document.getElementById("cfgVisionApiKey").value.trim(),
    model: document.getElementById("cfgVisionModel").value.trim(),
  };

  try {
    const resp = await fetch("/api/config/test-connection", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(testBody),
    });
    const data = await resp.json();

    if (data.success) {
      let html = `<strong>✅ 视觉模型连接成功！</strong><br>`;
      html += `平台: <b>${data.provider || "百炼"}</b> | 模型: <code>${data.test_model || testBody.model}</code><br>`;
      if (data.response_preview) {
        html += `<div class="test-model-info">回复预览: "${escapeHtml(data.response_preview)}"</div>`;
      }
      resultEl.className = "test-result show success";
      resultEl.innerHTML = html;
      addLog(`视觉模型连接测试成功: ${data.test_model}`, "success");
    } else {
      resultEl.className = "test-result show error";
      resultEl.innerHTML = `<strong>❌ 连接失败</strong><br>${escapeHtml(data.error)}`;
      addLog(`视觉模型连接测试失败: ${data.error}`, "error");
    }
  } catch (e) {
    resultEl.className = "test-result show error";
    resultEl.innerHTML = `<strong>❌ 请求异常</strong>${escapeHtml(e.message)}`;
    addLog(`视觉模型连接测试异常: ${e.message}`, "error");
  }

  btn.disabled = false;
  btn.innerHTML = '<span class="btn-icon">👁</span>测试视觉模型连接';
}

async function fetchOllamaModels() {
  const listEl = document.getElementById("ollamaModelsList");
  listEl.innerHTML = '<div style="padding:12px;color:var(--text-muted);font-size:12px;">获取中...</div>';
  listEl.classList.add("show");

  const baseUrl = document.getElementById("cfgOllamaUrl").value.trim() || "http://localhost:11434";

  try {
    const resp = await fetch(`/api/ollama/models`);
    const data = await resp.json();

    if (data.models && data.models.length > 0) {
      listEl.innerHTML = data.models.map(m =>
        `<div class="model-item" onclick="selectOllamaModel('${m}')">${m}</div>`
      ).join("");
      addLog(`发现 ${data.models.length} 个 Ollama 模型`, "info");
    } else {
      listEl.innerHTML = `<div style="padding:12px;color:var(--danger);font-size:12px;">${data.error || "未发现可用模型"}</div>`;
    }
  } catch (e) {
    listEl.innerHTML = `<div style="padding:12px;color:var(--danger);font-size:12px;">获取失败: ${e.message}</div>`;
  }
}

function selectOllamaModel(modelName) {
  document.getElementById("cfgOllamaModel").value = modelName;
  document.getElementById("ollamaModelsList").classList.remove("show");
  addLog(`选择模型: ${modelName}`, "info");
}

function togglePasswordVisibility(btn) {
  const input = btn.previousElementSibling;
  if (input.type === "password") {
    input.type = "text";
    btn.textContent = "🙈";
  } else {
    input.type = "password";
    btn.textContent = "👁";
  }
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

/* ===== UI Update Functions ===== */
function updateUI(data) {
  updateStateBadge(data.state);
  updateStats(data);

  const previewSelect = document.getElementById("previewIterSelect");
  const autoPreview = previewSelect && previewSelect.value === "-1";
  const history = data.iteration_history || [];
  if (autoPreview && history.length > 0 && data.state !== "idle") {
    const prevLen = scoreHistory.length;
    if (history.length > prevLen) {
      loadIterationHTML(-1);
    }
  }

  updateIterationTable(history);
  updateSkills(data.skills || {});
  updateChart(history);

  const runningStates = ["parsing_document", "building_html", "comparing", "evolving", "solidifying"];
  const terminalStates = ["completed", "converged", "interrupted", "error"];

  if (runningStates.includes(data.state)) {
    taskRunning = true;
  } else if (terminalStates.includes(data.state)) {
    taskRunning = false;
    if (data.state === "converged") {
      addLog(`🎉 收敛完成! 最终分数: ${data.best_score?.toFixed(3)}`, "success");
    } else if (data.state === "completed") {
      addLog(`🎉 任务完成! 最终分数: ${data.best_score?.toFixed(3)}`, "success");
    } else if (data.state === "interrupted") {
      addLog(t('taskInterrupted'), "warning");
    } else if (data.state === "error") {
      addLog(`错误: ${data.error_message}`, "error");
    }
  }

  const btnStart = document.getElementById("btnStart");
  if (taskRunning) {
    btnStart.disabled = true;
    btnStart.textContent = t('taskRunning');
  } else {
    btnStart.disabled = false;
    btnStart.textContent = "开始重构";
  }

  document.getElementById("btnPause").disabled = !runningStates.includes(data.state);
  document.getElementById("btnResume").disabled = data.state !== "paused";
  document.getElementById("btnInterrupt").disabled = data.state === "idle" || data.state === "converged" || data.state === "completed";
}

function updateStateBadge(state) {
  const statusText = document.getElementById("statusText");
  const statusDot = document.querySelector(".status-dot");
  const stateMap = {
    idle: { text: t('stateIdle'), color: "var(--success)" },
    parsing_document: { text: t('stateParsing'), color: "#22d3ee" },
    building_html: { text: t('stateBuilding'), color: "var(--primary)" },
    comparing: { text: t('stateComparing'), color: "#22d3ee" },
    evolving: { text: t('stateEvolving'), color: "var(--purple)" },
    solidifying: { text: t('stateSolidifying'), color: "var(--warning)" },
    paused: { text: t('statePaused'), color: "var(--warning)" },
    converged: { text: t('stateConverged'), color: "var(--success)" },
    completed: { text: t('stateCompleted'), color: "var(--success)" },
    interrupted: { text: t('stateInterrupted'), color: "var(--warning)" },
    error: { text: t('stateError'), color: "var(--danger)" },
    running: { text: t('stateRunning'), color: "var(--primary)" }
  };
  const stateInfo = stateMap[state] || { text: state, color: "var(--text-secondary)" };
  statusText.textContent = stateInfo.text;
  statusDot.style.background = stateInfo.color;
}

function updateStats(data) {
  document.getElementById("statFilename").textContent = data.filename || data.pdf_filename || "-";
  document.getElementById("statPages").textContent = data.total_pages || "-";
  document.getElementById("statIteration").textContent = `${data.current_iteration || 0} / ${data.max_iterations || 0}`;
  document.getElementById("statBestScore").textContent = (data.best_score || 0).toFixed(3);
  document.getElementById("statBestIter").textContent = data.best_iteration || "-";

  const frozenStates = ["completed", "converged", "interrupted", "error"];
  const isFrozen = frozenStates.includes(data.state);
  const elapsedEl = document.getElementById("statElapsed");
  if (isFrozen && elapsedEl.dataset.frozen !== "true") {
    elapsedEl.textContent = formatTime(data.elapsed_time || 0);
    elapsedEl.dataset.frozen = "true";
  } else if (!isFrozen) {
    elapsedEl.dataset.frozen = "false";
    elapsedEl.textContent = formatTime(data.elapsed_time || 0);
  }

  const modelMode = data.model_mode || "-";
  const modelModeEl = document.getElementById("statModelMode");
  if (modelModeEl) {
    let displayMode = modelMode;
    if (modelMode === "hybrid") displayMode = "混合";
    else if (modelMode === "vision") displayMode = "多模态";
    else if (modelMode === "text") displayMode = "文本";
    modelModeEl.textContent = displayMode;
  }

  const activityEl = document.getElementById("currentActivity");
  if (activityEl) {
    const activity = data.activity || "";
    const progress = data.activity_progress || [];
    if (activity) {
      activityEl.textContent = activity;
      if (progress && progress.length === 2 && progress[1] > 0) {
        const pct = Math.round((progress[0] / progress[1]) * 100);
        activityEl.textContent = `${activity} (${progress[0]}/${progress[1]} - ${pct}%)`;
      }
    } else {
      activityEl.textContent = "-";
    }
  }

  const progress = calculateProgress(data);
  document.getElementById("progressFill").style.width = `${Math.min(progress.percent, 100)}%`;
  document.getElementById("progressPercent").textContent = `${Math.round(progress.percent)}%`;
  document.getElementById("progressSubstate").textContent = progress.label;

  const textModelName = data.llm_model || "-";
  const visionModelName = data.vision_model || null;
  document.getElementById("textModelName").textContent = textModelName;
  if (visionModelName) {
    document.getElementById("visionModelBadge").style.display = "flex";
    document.getElementById("visionModelName").textContent = visionModelName;
  } else {
    document.getElementById("visionModelBadge").style.display = "none";
  }
}

function calculateProgress(data) {
  const state = data.state || "idle";
  const maxIter = data.max_iterations || 1;
  const curIter = data.current_iteration || 0;

  const stateLabels = {
    idle: t('progressIdle'),
    parsing_document: t('progressParsing'),
    building_html: t('progressBuilding'),
    comparing: t('progressComparing'),
    evolving: t('progressEvolving'),
    converged: t('progressConverged'),
    solidifying: t('progressSolidifying'),
    completed: t('progressCompleted'),
    paused: t('progressPaused'),
    interrupted: t('progressInterrupted'),
    error: t('progressError'),
  };

  let label = stateLabels[state] || state;

  if (state === "idle") return { percent: 0, label };
  if (state === "error" || state === "interrupted") return { percent: (curIter / maxIter) * 90, label };

  if (state === "parsing_document") return { percent: 3, label };

  if (state === "completed") return { percent: 100, label };

  if (state === "solidifying" || state === "converged") return { percent: 95, label };

  const iterBase = 5;
  const iterRange = 90;
  const iterProgress = (curIter - 1) / maxIter * iterRange;

  const subStateWeights = {
    building_html: 0.4,
    comparing: 0.3,
    evolving: 0.3,
  };
  const subWeight = subStateWeights[state] || 0;
  let subProgress = (1 / maxIter) * iterRange * subWeight;

  if (state === "building_html" && data.activity_progress && data.activity_progress[1] > 0) {
    const [current, total] = data.activity_progress;
    subProgress = (current / total) * (iterRange * subWeight / maxIter);
  }

  if (state === "comparing" && data.activity_progress && data.activity_progress[1] > 0) {
    const [current, total] = data.activity_progress;
    subProgress = (current / total) * (iterRange * subWeight / maxIter);
    if (data.activity) {
      label = data.activity;
    }
  }

  const percent = iterBase + iterProgress + subProgress;

  return { percent: Math.min(percent, 99), label };
}

function updateIterationTable(history) {
  const tbody = document.getElementById("iterTableBody");
  const previewSelect = document.getElementById("previewIterSelect");

  if (!history.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="empty-cell">${t('waitingForTask')}...</td></tr>`;
    previewSelect.innerHTML = `<option value="-1">${t('latestVersion')}</option>`;
    return;
  }

  const bestIter = history.reduce((best, h) => h.overall_score > best.overall_score ? h : best, history[0]);

  tbody.innerHTML = history.map(h => {
    const isBest = h.iteration === bestIter.iteration;
    return `<tr class="iter-row${isBest ? ' best-iter' : ''}" onclick="selectIteration(${h.iteration})" title="点击预览迭代 ${h.iteration}">
      <td>${h.iteration}${isBest ? ' ⭐' : ''}</td>
      <td class="${scoreClass(h.overall_score)}">${h.overall_score?.toFixed(3)}</td>
      <td class="${scoreClass(h.text_score)}">${h.text_score?.toFixed(3)}</td>
      <td class="${scoreClass(h.structure_score)}">${h.structure_score?.toFixed(3)}</td>
      <td class="${scoreClass(h.style_score)}">${h.style_score?.toFixed(3)}</td>
      <td>${h.duration?.toFixed(1)}s</td>
    </tr>`;
  }).join("");

  previewSelect.innerHTML = `<option value="-1">${t('latestVersion')}</option>` +
    `<option value="0">${currentLang === 'en' ? 'Best Version' : '最佳版本'}</option>` +
    history.map(h => `<option value="${h.iteration}">${currentLang === 'en' ? 'Iteration' : '迭代'} ${h.iteration}${h.iteration === bestIter.iteration ? ' ⭐' : ''}</option>`).join("");

  if (history.length > 0) {
    previewSelect.value = "-1";
  }
}

function selectIteration(iteration) {
  const previewSelect = document.getElementById("previewIterSelect");
  previewSelect.value = iteration;
  loadIterationHTML(iteration);
}

function updateSkills(skills) {
  document.getElementById("skillPrompts").textContent = skills.prompt_additions_count || 0;
  document.getElementById("skillCss").textContent = skills.css_templates_count || 0;
  document.getElementById("skillRules").textContent = skills.rules_count || 0;
  document.getElementById("skillStrategies").textContent = skills.strategies_count || 0;
  document.getElementById("skillEvolutions").textContent = skills.evolution_count || 0;
}

function updateChart(history) {
  if (!history.length) return;
  scoreHistory = history;
  drawChart();
}

function drawChart() {
  const canvas = document.getElementById("scoreChart");
  const container = canvas.parentElement;
  const rect = container.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;

  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  canvas.style.width = rect.width + "px";
  canvas.style.height = rect.height + "px";

  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);

  const w = rect.width;
  const h = rect.height;
  const padding = { top: 24, right: 20, bottom: 36, left: 48 };
  const chartW = w - padding.left - padding.right;
  const chartH = h - padding.top - padding.bottom;

  ctx.clearRect(0, 0, w, h);

  ctx.fillStyle = "#0d1321";
  ctx.fillRect(0, 0, w, h);

  ctx.strokeStyle = "#1e2d4a";
  ctx.lineWidth = 0.5;
  for (let i = 0; i <= 4; i++) {
    const y = padding.top + (chartH / 4) * i;
    ctx.beginPath();
    ctx.moveTo(padding.left, y);
    ctx.lineTo(w - padding.right, y);
    ctx.stroke();

    ctx.fillStyle = "#5a6f94";
    ctx.font = "10px sans-serif";
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.fillText((1 - i * 0.25).toFixed(2), padding.left - 8, y);
  }

  if (scoreHistory.length < 1) return;

  const lines = [
    { key: "overall_score", color: "#5b7fff", label: "总分" },
    { key: "text_score", color: "#22c55e", label: "文本" },
    { key: "structure_score", color: "#a78bfa", label: "结构" },
    { key: "style_score", color: "#f59e0b", label: "样式" },
  ];

  const xStep = chartW / Math.max(scoreHistory.length - 1, 1);

  lines.forEach(line => {
    ctx.strokeStyle = line.color;
    ctx.lineWidth = 2;
    ctx.beginPath();

    scoreHistory.forEach((h, i) => {
      const x = padding.left + xStep * i;
      const score = Math.max(0, Math.min(1, h[line.key] || 0));
      const y = padding.top + chartH * (1 - score);
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });

    ctx.stroke();

    ctx.fillStyle = line.color;
    scoreHistory.forEach((h, i) => {
      const x = padding.left + xStep * i;
      const score = Math.max(0, Math.min(1, h[line.key] || 0));
      const y = padding.top + chartH * (1 - score);
      ctx.beginPath();
      ctx.arc(x, y, 3, 0, Math.PI * 2);
      ctx.fill();
    });
  });

  ctx.fillStyle = "#5a6f94";
  ctx.font = "10px sans-serif";
  ctx.textBaseline = "top";
  const maxIterations = scoreHistory.length;

  scoreHistory.forEach((h, i) => {
    const x = padding.left + xStep * i;
    const label = `#${h.iteration || (i + 1)}`;

    if (maxIterations <= 12 || i === 0 || i === maxIterations - 1 || i % Math.ceil(maxIterations / 12) === 0) {
      ctx.save();
      ctx.translate(x, padding.top + chartH + 8);
      ctx.textAlign = "center";
      ctx.fillText(label, 0, 0);
      ctx.restore();
    }
  });

  const legendY = h - 12;
  let legendX = padding.left;
  ctx.font = "11px sans-serif";
  ctx.textBaseline = "middle";
  lines.forEach((line) => {
    ctx.fillStyle = line.color;
    ctx.fillRect(legendX, legendY - 5, 10, 10);
    ctx.fillStyle = "#8b9dc3";
    ctx.textAlign = "left";
    ctx.fillText(line.label, legendX + 14, legendY);
    legendX += ctx.measureText(line.label).width + 28;
  });
}

async function loadIterationHTML(iteration) {
  try {
    const resp = await fetch(`/api/html?iteration=${iteration}`);
    const data = await resp.json();
    if (data.html) {
      currentHTML = data.html;
      updatePreview(data.html);
    }
  } catch (e) {
    addLog(`加载HTML失败: ${e.message}`, "error");
  }
}

function updatePreview(html) {
  const iframe = document.getElementById("htmlPreview");
  const placeholder = document.getElementById("previewEmpty");

  if (html) {
    placeholder.style.display = "none";
    iframe.style.display = "block";
    const doc = iframe.contentDocument || iframe.contentWindow.document;
    doc.open();
    doc.write(html);
    doc.close();
  } else {
    placeholder.style.display = "flex";
    iframe.style.display = "none";
  }
}

function useTemplate(template) {
  const taskInput = document.getElementById("taskDescription");
  const templates = {
    basic: "将文档转换为结构化的HTML，保留原文的格式和样式，确保内容完整准确。",
    optimize: "将文档转换为美观的HTML，优化排版和布局，增强可读性，保留所有内容和格式。",
    sensitive: "将文档转换为HTML，去除所有敏感词和敏感信息，保留其他内容的完整性和格式。"
  };
  taskInput.value = templates[template] || "";
  addLog(`使用模板: ${template}`, "info");
}

function refreshPreview() { loadIterationHTML(document.getElementById("previewIterSelect").value); }

async function exportDocument(format) {
  if (!currentHTML) { addLog(t('noHtmlToPreview'), "warning"); return; }

  const filename = document.getElementById("statFilename")?.textContent || "export";
  const btnText = format === 'docx' ? 'DOCX' : 'PDF';
  const originalBtn = event?.target || document.querySelector(`.btn-export[onclick*="exportDocument('${format}')"]`);

  addLog(`正在导出${btnText}...`, "info");

  try {
    if (originalBtn && originalBtn.textContent) {
      const originalText = originalBtn.textContent;
      originalBtn.textContent = '⏳ 导出中...';
      originalBtn.disabled = true;
    }

    const resp = await fetch("/api/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        format: format,
        html: currentHTML,
        filename: filename
      })
    });
    const data = await resp.json();

    if (data.success) {
      addLog(`${btnText} 导出成功: ${data.path}`, "success");
    } else {
      addLog(`${btnText} 导出失败: ${data.error}`, "error");
    }
  } catch (e) {
    addLog(`${btnText} 导出异常: ${e.message}`, "error");
  } finally {
    if (originalBtn && originalBtn.textContent) {
      originalBtn.textContent = format === 'docx' ? '📄 DOCX' : '📕 PDF';
      originalBtn.disabled = false;
    }
  }
}

function openHTMLNewTab() {
  if (!currentHTML) { addLog(t('noHtmlToPreview'), "warning"); return; }
  const blob = new Blob([currentHTML], { type: "text/html" });
  const url = URL.createObjectURL(blob);
  window.open(url, "_blank");
}

function toggleCollapse(element) {
  const section = element.closest('.collapsible');
  section.classList.toggle('collapsed');
}

function updateButtons(state) {
  const btnStart = document.getElementById("btnStart");
  if (taskRunning) {
    btnStart.disabled = true;
    btnStart.textContent = t('taskRunning');
  } else if (state === "running") {
    btnStart.disabled = true;
    btnStart.textContent = t('taskRunning');
  } else {
    btnStart.disabled = false;
    btnStart.textContent = t('startRebuild');
  }
  document.getElementById("btnPause").disabled = state !== "running";
  document.getElementById("btnResume").disabled = state !== "paused";
  document.getElementById("btnInterrupt").disabled = state === "idle" || state === "converged";
}

function addLog(message, type = "info") {
  const time = new Date().toLocaleTimeString();
  const entry = document.createElement("div");
  entry.className = `log-entry ${type}`;
  entry.textContent = `[${time}] ${message}`;

  const containers = ["logContainer", "statusLogContainer"];
  containers.forEach(id => {
    const container = document.getElementById(id);
    if (container) {
      container.appendChild(entry.cloneNode(true));
      container.scrollTop = container.scrollHeight;
    }
  });
}

function scoreClass(score) {
  if (score >= 0.8) return "score-high";
  if (score >= 0.5) return "score-mid";
  return "score-low";
}

// ========== HTML Editor Functions ==========
let editorState = {
  currentHTML: "",
  originalHTML: "",
  undoStack: [],
  selectedElement: null,
  pdfPath: null,
  currentPDFPage: 1,
  totalPDFPages: 1
};

function openHTMLEditor() {
  const modal = document.getElementById("htmlEditorModal");
  if (!modal) return;
  modal.style.display = "flex";
  modal.style.zIndex = "9999";
  
  const currentHTML = getCurrentIterationHTML();
  if (!currentHTML) {
    alert("没有可编辑的HTML");
    closeEditor();
    return;
  }
  
  editorState.originalHTML = currentHTML;
  editorState.currentHTML = currentHTML;
  editorState.undoStack = [];
  
  const editor = document.getElementById("htmlEditor");
  if (editor) {
    editor.innerHTML = currentHTML;
    setupEditorEvents(editor);
  }
  
  loadEditorPDF();
}

function closeEditor() {
  const modal = document.getElementById("htmlEditorModal");
  if (modal) modal.style.display = "none";
}

function loadEditorPDF() {
  const pdfPath = window.currentPdfPath || document.getElementById("pdfPath")?.value;
  if (!pdfPath) {
    document.querySelector('.editor-pdf-panel').style.display = 'none';
    document.querySelector('.editor-html-panel').style.width = '100%';
    addLog(t('noPdfEditMode'), "info");
    return;
  }
  
  editorState.pdfPath = pdfPath;
  const pdfUrl = `/api/pdf/${encodeURIComponent(pdfPath)}`;
  const iframe = document.getElementById("pdfEditorFrame");
  if (iframe) {
    iframe.src = pdfUrl;
    addLog(t('pdfLoaded'), "success");
  }
}

function pdfEditorPrevPage() {
  if (editorState.currentPDFPage > 1) {
    editorState.currentPDFPage--;
    goToPDFPage(editorState.currentPDFPage);
  }
}

function pdfEditorNextPage() {
  if (editorState.currentPDFPage < editorState.totalPDFPages) {
    editorState.currentPDFPage++;
    goToPDFPage(editorState.currentPDFPage);
  }
}

function goToPDFPage(pageNum) {
  const iframe = document.getElementById("pdfEditorFrame");
  if (iframe && editorState.pdfPath) {
    iframe.src = `/api/pdf/${encodeURIComponent(editorState.pdfPath)}#page=${pageNum}`;
    document.getElementById("pdfEditorPageNum").textContent = pageNum;
  }
}

function setupEditorEvents(editor) {
  editor.addEventListener("click", function(e) {
    if (e.target.tagName === "IMG" || e.target.tagName === "TABLE") {
      selectElement(e.target);
    }
  });
  
  editor.addEventListener("input", function() {
    saveUndoState();
  });
}

function selectElement(element) {
  if (editorState.selectedElement) {
    editorState.selectedElement.classList.remove("selected");
  }
  editorState.selectedElement = element;
  element.classList.add("selected");
}

function saveUndoState() {
  const editor = document.getElementById("htmlEditor");
  if (!editor) return;
  editorState.undoStack.push(editor.innerHTML);
  if (editorState.undoStack.length > 50) {
    editorState.undoStack.shift();
  }
}

function editorUndo() {
  if (editorState.undoStack.length === 0) return;
  const editor = document.getElementById("htmlEditor");
  if (!editor) return;
  const prevState = editorState.undoStack.pop();
  editor.innerHTML = prevState;
  setupEditorEvents(editor);
}

function editorDeleteSelected() {
  if (!editorState.selectedElement) {
    alert("请先点击选择要删除的元素（图片或表格）");
    return;
  }
  saveUndoState();
  editorState.selectedElement.remove();
  editorState.selectedElement = null;
}

function insertLocalImage() {
  const input = document.createElement("input");
  input.type = "file";
  input.accept = "image/*";
  input.onchange = function(e) {
    const file = e.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = function(event) {
      const img = document.createElement("img");
      img.src = event.target.result;
      img.style.maxWidth = "100%";
      img.style.cursor = "move";
      img.onclick = function() { selectElement(img); };
      
      saveUndoState();
      const editor = document.getElementById("htmlEditor");
      editor.appendChild(img);
      editor.appendChild(document.createElement("br"));
      
      addLog(`已插入图片: ${file.name}`, "success");
    };
    reader.readAsDataURL(file);
  };
  input.click();
}

async function saveEditedHTML() {
  const editor = document.getElementById("htmlEditor");
  if (!editor) return;
  
  const editedHTML = editor.innerHTML;
  const fullHTML = wrapHTMLDocument(editedHTML);
  
  try {
    const response = await fetch("/api/save-edited-html", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        html: fullHTML,
        iteration: getCurrentIteration()
      })
    });
    
    if (!response.ok) throw new Error("保存失败");
    
    addLog(t('htmlSavedSuccess'), "success");
    closeEditor();
    
    refreshPreview();
  } catch (error) {
    addLog(`保存失败: ${error.message}`, "error");
  }
}

function wrapHTMLDocument(bodyContent) {
  return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Document Rebuild</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px; line-height: 1.6; color: #333; max-width: 800px; margin: 0 auto; }
    img { max-width: 100%; height: auto; display: block; margin: 10px 0; }
    table { border-collapse: collapse; width: 100%; margin: 10px 0; }
    th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
    p { margin: 10px 0; }
  </style>
</head>
<body>
${bodyContent}
</body>
</html>`;
}

function getCurrentIterationHTML() {
  const previewFrame = document.getElementById("htmlPreview");
  if (!previewFrame || !previewFrame.contentDocument) return null;
  return previewFrame.contentDocument.documentElement.outerHTML;
}

function getCurrentIteration() {
  const select = document.getElementById("previewIterSelect");
  return select ? select.value : "-1";
}

function clearLogs() {
  const containers = ["logContainer", "statusLogContainer"];
  containers.forEach(id => {
    const container = document.getElementById(id);
    if (container) {
      container.innerHTML = "";
    }
  });
  addLog(t('logsCleared'), "info");
}

function formatTime(seconds) {
  if (seconds < 60) return `${Math.round(seconds)}s`;
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return `${m}m ${s}s`;
}

function formatBytes(bytes) {
  if (!bytes) return "0B";
  const k = 1024;
  const sizes = ["B", "KB", "MB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + sizes[i];
}

function loadSkills() {
  fetch("/api/skills")
    .then(resp => {
      if (!resp.ok) throw new Error(`HTTP error! status: ${resp.status}`);
      return resp.json();
    })
    .then(data => {
      if (data && typeof data === 'object') {
        const promptAdditionsCount = data.prompt_additions ? data.prompt_additions.length : 0;
        const cssTemplatesCount = data.css_templates ? data.css_templates.length : 0;
        const rulesCount = data.rules ? data.rules.length : 0;
        const strategiesCount = data.strategies ? data.strategies.length : 0;
        
        document.getElementById("skillPrompts").textContent = promptAdditionsCount;
        document.getElementById("skillCss").textContent = cssTemplatesCount;
        document.getElementById("skillRules").textContent = rulesCount;
        document.getElementById("skillStrategies").textContent = strategiesCount;
      }
    })
    .catch(e => {
      console.error("加载技能详情失败:", e);
    });
}

// 确保DOM加载完成后再执行
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => { loadSkills(); loadConfigToUI(); });
} else {
  loadSkills();
  loadConfigToUI();
}

window.addEventListener("load", () => {
  connectWS();
  drawChart();
  window.addEventListener("resize", drawChart);
  
  const savedLang = localStorage.getItem('pdfRebuildLang') || 'zh';
  currentLang = savedLang;
  const langSelect = document.getElementById('langSelect');
  if (langSelect) langSelect.value = savedLang;
  
  updateUITexts();
});

window.addEventListener("beforeunload", () => {
  if (ws) ws.close();
});
