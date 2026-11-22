export default {
    rules: {
        'type-enum': [
            2,
            'always',
            ['feat', 'fix', 'refactor', 'test', 'docs', 'chore', 'build', 'ci', 'perf', 'revert'],
        ],
        'subject-full-stop': [2, 'never', '.'],
        'subject-empty': [2, 'never'],
        'header-max-length': [2, 'always', 100],
    },
};
