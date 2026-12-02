module.exports = {
  platform: 'forgejo',
  endpoint: 'http://forgejo:3000/api/v1',
  autodiscover: true,
  gitAuthor: 'Renovate Bot <renovate@homelab.git>',
  onboarding: true,
  onboardingConfig: {
    extends: ['config:recommended'],
  },
};
