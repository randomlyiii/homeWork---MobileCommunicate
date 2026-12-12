% test_simple.m — MATLAB 驱动链路联调（移动通信期末作业）
% 验证：脚本路径锚定、版本/工具箱输出、绘图与 PNG 导出
thisDir  = fileparts(mfilename('fullpath'));
projRoot = fileparts(thisDir);
figDir   = fullfile(projRoot, 'figures');
if ~exist(figDir, 'dir'), mkdir(figDir); end

disp('=== MATLAB 链路测试 ===')
disp(['版本: ' version])
v = ver;
disp(['产品: ' strjoin({v.Name}, ' | ')])

x = 0:0.01:2*pi;
fig = figure('Visible', 'off');
plot(x, sin(x), 'LineWidth', 1.5); grid on
xlabel('x'); ylabel('sin(x)'); title('MATLAB 链路测试')

pngPath = fullfile(figDir, 'test_simple.png');
if exist('exportgraphics', 'file')
    exportgraphics(fig, pngPath, 'Resolution', 300);
else
    print(fig, pngPath, '-dpng', '-r300');
end
close(fig)
disp(['已导出: ' pngPath])
disp('=== 测试通过 ===')
