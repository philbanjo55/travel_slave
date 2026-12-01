module.exports = { AppState: { addEventListener: () => ({ remove() {} }), currentState: 'active' }, Platform: { OS: 'android', select: (o) => o.android ?? o.default } };
