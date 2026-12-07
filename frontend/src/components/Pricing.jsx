import { Check, Crown, Rocket, Sparkles } from 'lucide-react';

/**
 * 付费引导 / 能力展示区
 */
const plans = [
  {
    name: '免费版',
    icon: Sparkles,
    iconBg: 'bg-gray-100',
    iconColor: 'text-gray-500',
    price: '¥0',
    period: '/永久',
    description: '偶尔用用也挺好',
    features: [
      '每日 5 次下载',
      '最高 720P 画质',
      '单文件下载',
      '有广告',
      '基础平台支持',
    ],
    cta: '免费开始',
    ctaStyle: 'bg-white text-gray-700 border border-gray-200 hover:border-blue-300',
    highlight: false,
  },
  {
    name: 'VIP 会员',
    icon: Crown,
    iconBg: 'bg-gradient-to-br from-amber-400 to-orange-500',
    iconColor: 'text-white',
    price: '¥29',
    period: '/月',
    description: '重度用户首选',
    features: [
      '无限次下载',
      '4K / 1080P 高清',
      '批量下载',
      'MP3 音频提取',
      '无广告',
      '优先队列',
    ],
    cta: '立即升级',
    ctaStyle: 'bg-gradient-to-r from-blue-500 to-indigo-600 text-white shadow-lg shadow-blue-500/20 hover:shadow-xl hover:shadow-blue-500/30',
    highlight: true,
  },
  {
    name: 'Pro 专业版',
    icon: Rocket,
    iconBg: 'bg-gradient-to-br from-purple-500 to-pink-500',
    iconColor: 'text-white',
    price: '¥99',
    period: '/月',
    description: '团队/开发者',
    features: [
      'VIP 全部功能',
      'API 接口接入',
      '团队协作（5席）',
      '高级清晰度控制',
      '专属客服',
      'SLA 保障',
    ],
    cta: '联系我们',
    ctaStyle: 'bg-white text-purple-600 border border-purple-200 hover:border-purple-300',
    highlight: false,
  },
];

export default function Pricing() {
  return (
    <section id="features" className="px-6 py-16 relative z-10">
      <div className="max-w-5xl mx-auto">
        {/* 标题 */}
        <div className="text-center mb-12">
          <h2 className="text-3xl sm:text-4xl font-black text-gray-900 mb-4">
            选择适合你的{' '}
            <span className="bg-gradient-to-r from-blue-500 to-indigo-600 bg-clip-text text-transparent">
              下载方案
            </span>
          </h2>
          <p className="text-gray-500 text-lg">
            免费版满足日常需求，VIP/Pro 解锁更多强大功能
          </p>
        </div>

        {/* 价格卡片网格 */}
        <div className="grid md:grid-cols-3 gap-6">
          {plans.map((plan) => {
            const Icon = plan.icon;
            return (
              <div
                key={plan.name}
                className={`relative rounded-card p-6 transition-all duration-300 ${
                  plan.highlight
                    ? 'bg-gradient-to-b from-blue-50/80 to-indigo-50/80 border-2 border-blue-300 shadow-card hover:shadow-xl hover:-translate-y-1'
                    : 'bg-white/70 backdrop-blur-2xl border border-white/50 shadow-card-inner hover:shadow-card hover:-translate-y-1'
                }`}
              >
                {/* 热门标签 */}
                {plan.highlight && (
                  <div className="absolute -top-3 left-1/2 -translate-x-1/2 px-4 py-1 rounded-full bg-gradient-to-r from-amber-400 to-orange-500 text-white text-xs font-bold shadow-lg">
                    🔥 最受欢迎
                  </div>
                )}

                {/* 图标 */}
                <div className={`w-12 h-12 rounded-2xl ${plan.iconBg} flex items-center justify-center mb-4`}>
                  <Icon className={`w-6 h-6 ${plan.iconColor}`} />
                </div>

                {/* 名称 */}
                <h3 className="text-xl font-bold text-gray-800 mb-1">{plan.name}</h3>
                <p className="text-sm text-gray-500 mb-4">{plan.description}</p>

                {/* 价格 */}
                <div className="flex items-baseline gap-1 mb-6">
                  <span className="text-4xl font-black text-gray-900">{plan.price}</span>
                  <span className="text-gray-500">{plan.period}</span>
                </div>

                {/* 功能列表 */}
                <ul className="space-y-3 mb-6">
                  {plan.features.map((feature) => (
                    <li key={feature} className="flex items-start gap-2 text-sm text-gray-600">
                      <Check className={`w-4 h-4 mt-0.5 flex-shrink-0 ${
                        plan.highlight ? 'text-blue-500' : 'text-gray-400'
                      }`} />
                      {feature}
                    </li>
                  ))}
                </ul>

                {/* CTA 按钮 */}
                <button className={`w-full py-3 rounded-2xl font-bold transition-all hover:scale-[1.02] active:scale-[0.98] ${plan.ctaStyle}`}>
                  {plan.cta}
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
