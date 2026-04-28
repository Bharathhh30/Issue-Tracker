module.exports = {
  extends: ['@commitlint/config-conventional'],
  rules: {
    'type-enum': [
      2,
      'always',
      [
        'feat',     // new feature
        'fix',      // bug fix
        'chore',    // maintenance, dependency updates
        'docs',     // documentation only
        'style',    // formatting, no logic change
        'refactor', // code change, no feature or fix
        'test',     // adding or fixing tests
        'ci',       // CI/CD pipeline changes
        'perf',     // performance improvement
        'revert',   // revert a previous commit
      ],
    ],
    'subject-case': [2, 'always', 'lower-case'],
    'subject-empty': [2, 'never'],
    'subject-full-stop': [2, 'never', '.'],
    'header-max-length': [2, 'always', 72],
  },
};
