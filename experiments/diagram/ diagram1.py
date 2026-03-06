import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# 1. 数据准备（基于我们总结的实验 1, 3, 4 数据）
stages = ['No Context', 'Knowledge RAG', 'ArchVul Hybrid RAG']
gpt_fpr = [100, 90, 30]
claude_fpr = [100, 100, 10]

# 2. 设置学术图表样式 (白底网格，适合论文排版)
sns.set_theme(style="whitegrid", context="paper", font_scale=1.2)
plt.rcParams.update({'font.family': 'sans-serif', 'font.weight': 'bold'})

x = np.arange(len(stages))
width = 0.35

fig, ax = plt.subplots(figsize=(8, 6))

# 3. 绘制柱状图 (采用色盲友好且对比强烈的学术配色: 深橙色 vs 深绿色)
rects1 = ax.bar(x - width/2, gpt_fpr, width, label='ChatGPT (GPT-4o)', color='#d95f02', edgecolor='black', alpha=0.8)
rects2 = ax.bar(x + width/2, claude_fpr, width, label='Claude (Haiku)', color='#1b9e77', edgecolor='black', alpha=0.8)

# 4. 设置标签和标题
ax.set_ylabel('System-Level False Positive Rate (%)', fontweight='bold', fontsize=12)
ax.set_title('Impact of Context Levels on LLM False Positive Rate (FPR)', pad=20, fontweight='bold', fontsize=14)
ax.set_xticks(x)
ax.set_xticklabels(stages, fontweight='bold', fontsize=11)
ax.set_ylim(0, 115) # 留出顶部空间显示文字

# 5. 添加图例
ax.legend(loc='upper right', frameon=True, shadow=True)

# 6. 在柱子上自动标注具体数值
def autolabel(rects):
    for rect in rects:
        height = rect.get_height()
        ax.annotate(f'{height}%',
                    xy=(rect.get_x() + rect.get_width() / 2, height),
                    xytext=(0, 3),  # 垂直偏移3个像素
                    textcoords="offset points",
                    ha='center', va='bottom', fontweight='bold')

autolabel(rects1)
autolabel(rects2)

# 7. 导出高分辨率图片 (用于 LaTeX，建议保存为 .pdf 或 .svg)
plt.tight_layout()
plt.savefig('false_positive_rate_reduction.png', dpi=300, bbox_inches='tight')
plt.show()