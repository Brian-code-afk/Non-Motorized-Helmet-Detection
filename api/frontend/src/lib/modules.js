/** 模块配置：新增展示模块 = 这里加一条 + 一个组件，不新造页面骨架。 */
import HistoryPanel from '../components/HistoryPanel.vue'
import ModelPanel from '../components/ModelPanel.vue'

export const MODULES = [
  {
    id: 'model',
    title: '模型概览',
    hint: '当前权重、类别与运行环境；未加载时显示占位符',
    component: ModelPanel
  },
  {
    id: 'history',
    title: '历次检测',
    hint: '最近 20 次检测摘要，仅保存在服务进程内存中',
    component: HistoryPanel
  }
]
