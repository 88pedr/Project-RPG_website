const origin = process.env.ATLAS_TEST_URL
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(origin || '')) throw Error('Defina ATLAS_TEST_URL local')
module.exports = {
  ci: {
    collect: {
      url: [origin + '/app/atlas/'],
      numberOfRuns: 3,
      settings: { preset: 'desktop', chromeFlags: '--headless --disable-dev-shm-usage' }
    },
    assert: {
      assertions: {
        'first-contentful-paint': ['error',{ maxNumericValue:1499.999 }],
        interactive: ['error',{ maxNumericValue:2999.999 }]
      }
    }
  }
}
