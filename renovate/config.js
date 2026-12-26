module.exports = {
  platform: 'forgejo',
  endpoint: 'http://forgejo:3000/api/v1',

  repositories: [
    'Adminchilk_IRL_2007/HomeLabProject',
  ],

  autodiscover: false,
  onboarding: false,

  gitAuthor: 'Renovate Bot <renovate@homelab.git>',

  automerge: false,

  dependencyDashboard: {
    enabled: true,
  },
};
