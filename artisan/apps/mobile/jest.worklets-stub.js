/** Stub for Jest when react-native-worklets is not installed in the test env. */
module.exports = function workletsStub() {
  return { name: "worklets-stub", visitor: {} };
};
