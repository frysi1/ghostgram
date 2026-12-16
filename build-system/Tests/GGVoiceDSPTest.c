#include "GGVoiceDSP.h"
#include <assert.h>
#include <math.h>
#include <string.h>

int main(void) {
    GGVoiceParams params;
    GGVoiceParamsSetIdentity(&params);
    assert(GGVoiceParamsIsIdentity(&params));
    float samples[4096], original[4096];
    for (int i = 0; i < 4096; ++i) {
        samples[i] = sinf(i * 0.1f) * 0.2f;
    }
    memcpy(original, samples, sizeof(samples));
    GGVoiceChain *chain = GGVoiceChainCreate(&params, 48000);
    assert(chain);
    GGVoiceChainPrepare(chain, 48000);
    GGVoiceChainProcessFloat(chain, samples, 2048, 2, 48000);
    for (int i = 0; i < 4096; i += 2) {
        assert(samples[i] == samples[i + 1]);
        assert(fabsf(samples[i] - (original[i] + original[i + 1]) * 0.5f) < 1e-6f);
    }
    float neutral[4096];
    memcpy(neutral, samples, sizeof(samples));
    GGVoiceChainDestroy(chain);

    memcpy(samples, original, sizeof(samples));
    params.pitchSemitones = 3.0f;
    params.distortion = 0.4f;
    chain = GGVoiceChainCreate(&params, 48000);
    assert(chain);
    GGVoiceChainPrepare(chain, 48000);
    GGVoiceChainProcessFloat(chain, samples, 2048, 2, 48000);
    assert(memcmp(samples, neutral, sizeof(samples)));
    for (int i = 0; i < 4096; ++i) {
        assert(isfinite(samples[i]));
    }
    GGVoiceChainDestroy(chain);
    return 0;
}
