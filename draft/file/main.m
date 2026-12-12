% main.m — 低空网络 UAV 对地通信系统仿真主脚本
% 依据：方案.md (d) 节"仿真参数约定（冻结值）"
% 输出：figures/fig1.png ... fig7.png（300 dpi）
thisDir  = fileparts(mfilename('fullpath'));
projRoot = fileparts(thisDir);
figDir   = fullfile(projRoot, 'figures');
if ~exist(figDir,'dir'), mkdir(figDir); end
rng(2026);

%% 冻结参数
c0  = 3e8;   f0 = 2e9;                 % 光速 / 载频 2 GHz
Pt  = 30;                                % 发射功率 dBm
B   = 10e6;  N0 = -174;                  % 带宽 / 噪声谱密度 dBm/Hz
rho0 = Pt - (N0 + 10*log10(B));          % 参考发射信噪比 134 dB
Kdb = 10;  Kl = 10^(Kdb/10);             % Rician K（惯用值）
MC  = 1e5;                               % 蒙特卡洛样本数

% 环境表（Al-Hourani, GLOBECOM 2014, Table I）
envName = {'郊区','城区','密集城区'};
ea = [4.88 9.61 12.08];   eb = [0.43 0.16 0.11];
eetaL = [0.1 1.0 1.6];    eetaN = [21 20 23];
iU = 2;  iD = 3;                         % 城区 / 密集城区索引

%% 图1 系统几何示意图（H=100 m, d=500 m 代表点）
H1 = 100;  d1 = 500;
l1 = hypot(H1,d1);  th1 = atan2d(H1,d1);
fig = figure('Visible','off');  hold on
plot([-150 850],[0 0],'k-','LineWidth',2.5);                       % 地面
rectangle('Position',[150 0 120 48],'FaceColor',[0.88 0.88 0.88],'EdgeColor','k');
text(210,24,'建筑物','HorizontalAlignment','center','FontSize',11);
plot(0,0,'ko','MarkerFaceColor','w');                              % 投影点
plot(0,H1,'^','MarkerSize',14,'MarkerFaceColor',[0.85 0.33 0.10],'MarkerEdgeColor','k');
text(20,H1+22,'无人机 UAV','FontSize',11);
plot(d1,0,'rs','MarkerSize',12,'MarkerFaceColor',[0.20 0.60 0.90],'MarkerEdgeColor','k');
text(d1+30,8,'地面用户','FontSize',11);
plot([0 0],[0 H1],'k--','LineWidth',1.2);                          % 高度虚线
text(-140,H1/2,'H = 100 m','FontSize',11);
hLos  = plot([0 d1],[H1 0],'b-','LineWidth',2);                    % LoS
hNlos = plot([0 210 d1],[H1 48 0],'b--','LineWidth',1.5);          % NLoS（经建筑）
plot([0 d1],[-35 -35],'k-','LineWidth',1);                         % d 标注线
plot([0 0],[-28 -42],'k-',[d1 d1],[-28 -42],'k-');
text(d1/2,-62,'d = 500 m','HorizontalAlignment','center','FontSize',11);
text(215,95,sprintf('l = %.1f m',l1),'FontSize',11,'Rotation',-th1);
ang = linspace(180-th1,180,30);                                    % 仰角弧线
plot(d1+70*cosd(ang),70*sind(ang),'k-','LineWidth',1);
text(d1-118,28,'\theta','FontSize',13);
xlim([-150 850]);  ylim([-80 230]);
xlabel('水平位置 (m)');  ylabel('高度 (m)');
legend([hLos hNlos],{'LoS 链路','NLoS 链路'},'Location','northwest');
title('图1  UAV 对地通信系统几何模型');
saveFig(fig, figDir, 'fig1.png');

%% 图2 LoS 概率随仰角变化（三种环境）
thv = 1:90;
P2 = zeros(numel(thv),3);
for e = 1:3
    P2(:,e) = 1./(1 + ea(e)*exp(-eb(e)*(thv - ea(e))));
end
fig = figure('Visible','off');
plot(thv,P2(:,1),'-','LineWidth',1.8); hold on
plot(thv,P2(:,2),'--','LineWidth',1.8);
plot(thv,P2(:,3),'-.','LineWidth',1.8);
grid on;  box on;  xlim([1 90]);  ylim([0 1]);
xlabel('仰角 \theta (°)');  ylabel('LoS 概率 P_{LoS}');
legend(envName,'Location','southeast');
title('图2  LoS 概率随仰角的变化（Al-Hourani 模型）');
saveFig(fig, figDir, 'fig2.png');

%% 图3 中断概率 vs 发射信噪比（城区，d=500 m，H 对比 + 蒙特卡洛互验）
rhoVec = 90:140;  dfix = 500;  gth0 = 0;  Hset = [50 100 200];
P3 = zeros(numel(rhoVec),3);
for k = 1:3
    P3(:,k) = outAna(rhoVec,gth0,Hset(k),dfix,ea(iU),eb(iU),eetaL(iU),eetaN(iU),Kl,f0,c0);
end
Pmc = outMC(rhoVec,gth0,100,dfix,ea(iU),eb(iU),eetaL(iU),eetaN(iU),Kl,MC,f0,c0);
fig = figure('Visible','off');
semilogy(rhoVec,P3(:,1),'-o','MarkerIndices',1:5:51,'LineWidth',1.8); hold on
semilogy(rhoVec,P3(:,2),'-s','MarkerIndices',1:5:51,'LineWidth',1.8);
semilogy(rhoVec,P3(:,3),'-^','MarkerIndices',1:5:51,'LineWidth',1.8);
semilogy(rhoVec,Pmc,'k*','MarkerIndices',1:5:51,'LineWidth',1.2);
grid on;  box on;  ylim([1e-4 1]);
xlabel('发射信噪比 \rho (dB)');  ylabel('中断概率 P_{out}');
legend('H = 50 m','H = 100 m','H = 200 m','H = 100 m（蒙特卡洛）','Location','southwest');
title('图3  中断概率随发射信噪比的变化（城区，d = 500 m）');
saveFig(fig, figDir, 'fig3.png');

%% 图4 中断概率 vs 水平距离（城区 vs 密集城区）
dVec = 100:10:1000;  Hfix = 100;
P4u = outAna(rho0,gth0,Hfix,dVec,ea(iU),eb(iU),eetaL(iU),eetaN(iU),Kl,f0,c0);
P4d = outAna(rho0,gth0,Hfix,dVec,ea(iD),eb(iD),eetaL(iD),eetaN(iD),Kl,f0,c0);
fig = figure('Visible','off');
plot(dVec,P4u,'-','LineWidth',1.8); hold on
plot(dVec,P4d,'--','LineWidth',1.8);
grid on;  box on;
xlabel('水平距离 d (m)');  ylabel('中断概率 P_{out}');
legend('城区','密集城区','Location','northwest');
title('图4  中断概率随水平距离的变化（H = 100 m，\rho = 134 dB）');
saveFig(fig, figDir, 'fig4.png');

%% 图5 中断概率 vs 信噪比门限（城区 vs 密集城区）
gthVec = -10:20;
P5u = outAna(rho0,gthVec,Hfix,dfix,ea(iU),eb(iU),eetaL(iU),eetaN(iU),Kl,f0,c0);
P5d = outAna(rho0,gthVec,Hfix,dfix,ea(iD),eb(iD),eetaL(iD),eetaN(iD),Kl,f0,c0);
fig = figure('Visible','off');
semilogy(gthVec,P5u,'-','LineWidth',1.8); hold on
semilogy(gthVec,P5d,'--','LineWidth',1.8);
grid on;  box on;  ylim([1e-4 1]);
xlabel('信噪比门限 \gamma_{th} (dB)');  ylabel('中断概率 P_{out}');
legend('城区','密集城区','Location','southeast');
title('图5  中断概率随信噪比门限的变化（H = 100 m，d = 500 m）');
saveFig(fig, figDir, 'fig5.png');

%% 图6 平均容量 vs 发射信噪比（城区，d=500 m，H 对比）
C6 = zeros(numel(rhoVec),3);
for k = 1:3
    for i = 1:numel(rhoVec)
        C6(i,k) = capMC(rhoVec(i),Hset(k),dfix,ea(iU),eb(iU),eetaL(iU),eetaN(iU),Kl,MC,f0,c0);
    end
end
fig = figure('Visible','off');
plot(rhoVec,C6(:,1),'-o','MarkerIndices',1:5:51,'LineWidth',1.8); hold on
plot(rhoVec,C6(:,2),'-s','MarkerIndices',1:5:51,'LineWidth',1.8);
plot(rhoVec,C6(:,3),'-^','MarkerIndices',1:5:51,'LineWidth',1.8);
grid on;  box on;
xlabel('发射信噪比 \rho (dB)');  ylabel('平均容量 C (bit/s/Hz)');
legend('H = 50 m','H = 100 m','H = 200 m','Location','northwest');
title('图6  平均容量随发射信噪比的变化（城区，d = 500 m）');
saveFig(fig, figDir, 'fig6.png');

%% 图7 平均容量 vs 无人机高度（城区，d = 300/600 m）
Hvec = 20:5:500;  dset = [300 600];
C7 = zeros(numel(Hvec),2);
for j = 1:2
    for i = 1:numel(Hvec)
        C7(i,j) = capMC(rho0,Hvec(i),dset(j),ea(iU),eb(iU),eetaL(iU),eetaN(iU),Kl,MC,f0,c0);
    end
end
fig = figure('Visible','off');
plot(Hvec,C7(:,1),'-','LineWidth',1.8); hold on
plot(Hvec,C7(:,2),'--','LineWidth',1.8);
grid on;  box on;
xlabel('无人机高度 H (m)');  ylabel('平均容量 C (bit/s/Hz)');
legend('d = 300 m','d = 600 m','Location','southeast');
title('图7  平均容量随无人机高度的变化（城区，\rho = 134 dB）');
saveFig(fig, figDir, 'fig7.png');

disp('ALL-FIGURES-DONE');
fprintf('rho0 = %.1f dB\n', rho0);

%% ==================== 局部函数 ====================
function saveFig(fig, figDir, name)
    exportgraphics(fig, fullfile(figDir, name), 'Resolution', 300);
    close(fig);
end

function [pl, Gl, Gn] = chan(H, d, a, b, etaL, etaN, f0, c0)
% 返回 LoS 概率与 LoS/NLoS 线性功率增益（含路径损耗）
    l  = hypot(H, d);
    th = atan2d(H, d);
    pl = 1./(1 + a.*exp(-b.*(th - a)));
    fs = 20*log10(l) + 20*log10(f0) + 20*log10(4*pi/c0);
    Gl = 10.^(-(fs + etaL)./10);
    Gn = 10.^(-(fs + etaN)./10);
end

function P = outAna(rhoDb, gthDb, H, d, a, b, etaL, etaN, Kl, f0, c0)
% 解析中断概率：两状态混合 CDF（LoS: Rician/Marcum Q；NLoS: Rayleigh）
    [pl, Gl, Gn] = chan(H, d, a, b, etaL, etaN, f0, c0);
    rl  = 10.^(rhoDb(:).'/10);
    x   = 10.^(gthDb(:).'/10);
    gbL = rl .* Gl;
    gbN = rl .* Gn;
    Flo = 1 - marcumq(sqrt(2*Kl), sqrt(2*(Kl+1)*x./gbL));
    Fnl = 1 - exp(-x./gbN);
    P   = pl.*Flo + (1-pl).*Fnl;
    P   = P(:);
end

function P = outMC(rhoDb, gthDb, H, d, a, b, etaL, etaN, Kl, MC, f0, c0)
% 蒙特卡洛统计中断频率（与 outAna 互验）
    [pl, Gl, Gn] = chan(H, d, a, b, etaL, etaN, f0, c0);
    x = 10^(gthDb/10);
    P = zeros(size(rhoDb));
    for i = 1:numel(rhoDb)
        gbL = 10^(rhoDb(i)/10) * Gl;
        gbN = 10^(rhoDb(i)/10) * Gn;
        isL = rand(MC,1) < pl;
        h2  = -log(rand(MC,1));                 % Rayleigh: |h|^2 ~ Exp(1)
        nL  = nnz(isL);
        if nL > 0                               % Rician: 均值归一 |h|^2
            s  = sqrt(1/(2*(Kl+1)));
            hL = sqrt(Kl/(Kl+1)) + s*(randn(nL,1) + 1i*randn(nL,1));
            h2(isL) = abs(hL).^2;
        end
        gam = (isL.*gbL + ~isL.*gbN) .* h2;
        P(i) = mean(gam < x);
    end
end

function C = capMC(rhoDb, H, d, a, b, etaL, etaN, Kl, MC, f0, c0)
% 蒙特卡洛平均容量 E[log2(1+gamma)]
    [pl, Gl, Gn] = chan(H, d, a, b, etaL, etaN, f0, c0);
    gbL = 10^(rhoDb/10) * Gl;
    gbN = 10^(rhoDb/10) * Gn;
    isL = rand(MC,1) < pl;
    h2  = -log(rand(MC,1));
    nL  = nnz(isL);
    if nL > 0
        s  = sqrt(1/(2*(Kl+1)));
        hL = sqrt(Kl/(Kl+1)) + s*(randn(nL,1) + 1i*randn(nL,1));
        h2(isL) = abs(hL).^2;
    end
    gam = (isL.*gbL + ~isL.*gbN) .* h2;
    C   = mean(log2(1 + gam));
end
