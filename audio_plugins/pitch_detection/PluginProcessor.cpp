#include "PluginProcessor.h"
#include "PluginEditor.h"

//==============================================================================
AudioPluginAudioProcessor::AudioPluginAudioProcessor()
     : AudioProcessor (BusesProperties()
    .withInput  ("Input",  { 
                             juce::AudioChannelSet::stereo() }, true)
    .withOutput ("Output", juce::AudioChannelSet::stereo(), true))
{
}

AudioPluginAudioProcessor::~AudioPluginAudioProcessor()
{
}

//==============================================================================
const juce::String AudioPluginAudioProcessor::getName() const
{
    return JucePlugin_Name;
}

bool AudioPluginAudioProcessor::acceptsMidi() const
{
   #if JucePlugin_WantsMidiInput
    return true;
   #else
    return false;
   #endif
}

bool AudioPluginAudioProcessor::producesMidi() const
{
   #if JucePlugin_ProducesMidiOutput
    return true;
   #else
    return false;
   #endif
}

bool AudioPluginAudioProcessor::isMidiEffect() const
{
   #if JucePlugin_IsMidiEffect
    return true;
   #else
    return false;
   #endif
}

double AudioPluginAudioProcessor::getTailLengthSeconds() const
{
    return 0.0;
}

int AudioPluginAudioProcessor::getNumPrograms()
{
    return 1;   // NB: some hosts don't cope very well if you tell them there are 0 programs,
                // so this should be at least 1, even if you're not really implementing programs.
}

int AudioPluginAudioProcessor::getCurrentProgram()
{
    return 0;
}

void AudioPluginAudioProcessor::setCurrentProgram (int index)
{
    juce::ignoreUnused (index);
}

const juce::String AudioPluginAudioProcessor::getProgramName (int index)
{
    juce::ignoreUnused (index);
    return {};
}

void AudioPluginAudioProcessor::changeProgramName (int index, const juce::String& newName)
{
    juce::ignoreUnused (index, newName);
}

//==============================================================================
void AudioPluginAudioProcessor::prepareToPlay (double sampleRate, int samplesPerBlock)
{
    // Use this method as the place to do any pre-playback
    // initialisation that you need..
    sr = sampleRate;

    N = 2048;
    hopSize = 512;
    // 3) Define pitch range (Hz):
    const double minFreqHz = 80.0;    // lowest pitch we want to detect
    const double maxFreqHz = 1000.0;  // highest pitch

    maxLag = static_cast<int>(std::floor(sr / minFreqHz));  // e.g. 48k/80 ≈ 600
    minLag = static_cast<int>(std::ceil (sr / maxFreqHz));  // e.g. 48k/1000 ≈ 48

    circularBuffer.setSize(1, N+samplesPerBlock);
    circularBuffer.clear();

 // 6) Precompute a Hann window of length N:
    window.resize (N);
    for (int n = 0; n < N; ++n)
        window[n] = 0.5f * (1.0f - std::cos (2.0 * juce::MathConstants<double>::pi * n / (N - 1)));

    // 7) Reset our write pointer and analysis counter:
    writePos                  = 0;
    samplesSinceLastAnalysis = 0;
    
    
    juce::ignoreUnused (sampleRate, samplesPerBlock);
}

void AudioPluginAudioProcessor::releaseResources()
{
    // When playback stops, you can use this as an opportunity to free up any
    // spare memory, etc.
}

bool AudioPluginAudioProcessor::isBusesLayoutSupported (const BusesLayout& layouts) const
{
  #if JucePlugin_IsMidiEffect
    juce::ignoreUnused (layouts);
    return true;
  #else
    // This is the place where you check if the layout is supported.
    // In this template code we only support mono or stereo.
    // Some plugin hosts, such as certain GarageBand versions, will only
    // load plugins that support stereo bus layouts.
    if (layouts.getMainOutputChannelSet() != juce::AudioChannelSet::mono()
     && layouts.getMainOutputChannelSet() != juce::AudioChannelSet::stereo())
        return false;

    // This checks if the input layout matches the output layout
   #if ! JucePlugin_IsSynth
    if (layouts.getMainOutputChannelSet() != layouts.getMainInputChannelSet())
        return false;
   #endif

    return true;
  #endif
}

void AudioPluginAudioProcessor::processBlock (juce::AudioBuffer<float>& buffer,
                                              juce::MidiBuffer& midiMessages)
{
    juce::ignoreUnused (midiMessages);

    juce::ScopedNoDenormals noDenormals;
    auto totalNumInputChannels  = getTotalNumInputChannels();
    auto totalNumOutputChannels = getTotalNumOutputChannels();

    auto* inputChannelData = buffer.getReadPointer(0);
    int numSamples = buffer.getNumSamples();
    
    int bufSize = circularBuffer.getNumSamples();

    // In case we have more outputs than inputs, this code clears any output
    // channels that didn't contain input data, (because these aren't
    // guaranteed to be empty - they may contain garbage).
    // This is here to avoid people getting screaming feedback
    // when they first compile a plugin, but obviously you don't need to keep
    // this code if your algorithm always overwrites all the output channels.
    for (auto i = totalNumInputChannels; i < totalNumOutputChannels; ++i)
        buffer.clear (i, 0, buffer.getNumSamples());

    for (int i = 0; i < numSamples; ++i){
        circularBuffer.setSample(0, writePos, inputChannelData[i]);
        writePos ++;
        // DBG(writePos);

        if (writePos >= bufSize){
            writePos = 0;
        }
        
    }

    samplesSinceLastAnalysis += numSamples;
    DBG("samplesincelastanalysis: " << samplesSinceLastAnalysis << '\n');
    if (samplesSinceLastAnalysis >= hopSize){
        samplesSinceLastAnalysis -= hopSize;
        // DBG("Triggering analyseFrame()");
        analyseFrame();
    }
}

//==============================================================================
bool AudioPluginAudioProcessor::hasEditor() const
{
    return true; // (change this to false if you choose to not supply an editor)
}

juce::AudioProcessorEditor* AudioPluginAudioProcessor::createEditor()
{
    return new AudioPluginAudioProcessorEditor (*this);
}

//==============================================================================
void AudioPluginAudioProcessor::getStateInformation (juce::MemoryBlock& destData)
{
    // You should use this method to store your parameters in the memory block.
    // You could do that either as raw data, or use the XML or ValueTree classes
    // as intermediaries to make it easy to save and load complex data.
    juce::ignoreUnused (destData);
}

void AudioPluginAudioProcessor::setStateInformation (const void* data, int sizeInBytes)
{
    // You should use this method to restore your parameters from this memory block,
    // whose contents will have been created by the getStateInformation() call.
    juce::ignoreUnused (data, sizeInBytes);
}

//==============================================================================
// This creates new instances of the plugin..
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter()
{
    return new AudioPluginAudioProcessor();
}


void AudioPluginAudioProcessor::analyseFrame()
{
    // 1) Copy N samples from circularBuffer into a local frame[], applying window[n]
    // 2) Compute autocorrelation R[tau] over [minLag…maxLag]
    // 3) Find the tau that maximizes R[tau], optionally parabolically interpolate
    // 4) Convert tau → freqHz → MIDI note → noteName
    // 5) Store noteName under noteLock for the GUI to read
    std::vector<float> frame(N);

    int bufSize = circularBuffer.getNumSamples();
    int start = writePos - N;
    if (start < 0)
        start += bufSize;

    for (int n = 0; n < N; ++n){
        auto sample  = circularBuffer.getSample(0, (start+n) % bufSize);
        frame[n] = sample * window[n];
    }

    std::vector<double> acf (maxLag + 1, 0.0);
    // For each lag τ, sum frame[n] * frame[n+τ] over n = 0..N-τ-1
    for (int tau = minLag; tau <= maxLag; ++tau)
    {
        double sum = 0.0;
        // We use a pointer-like loop for speed; could also use std::inner_product
        for (int n = 0, limit = N - tau; n < limit; ++n)
            sum += double(frame[n]) * frame[n + tau];
        acf[tau] = sum;
    }


    // 3) Find the lag tau0 that maximizes acf[tau]
    int bestTau = std::max_element(acf.begin() + minLag,
                               acf.begin() + maxLag + 1)
              - acf.begin();

    // 4) Parabolic interpolation for sub-sample precision:
    //    Fit a parabola through (bestTau-1, y0), (bestTau, y1), (bestTau+1, y2)
    double y0 = acf[bestTau - 1];
    double y1 = acf[bestTau];
    double y2 = acf[bestTau + 1];
    // Vertex offset p = 0.5 * (y0 - y2) / (y0 - 2*y1 + y2)
    double denom = (y0 - 2.0 * y1 + y2);
    double p     = (denom == 0.0) ? 0.0
                                : 0.5 * (y0 - y2) / denom;
    double preciseTau = bestTau + p;

    // 5) Convert lag → frequency:
    double freqHz = sr / preciseTau;

    // Debug: print what we found
    DBG("bestTau    = " << bestTau);
    DBG("interp p   = " << p);
    DBG("preciseTau = " << preciseTau);
    DBG("freqHz     = " << freqHz);

    // 5) Map freqHz → MIDI note number (with cents) → noteName string
    double midiValue = 69.0 + 12.0 * std::log2 (freqHz / 440.0);
    int    midiNote  = int (std::lround (midiValue));

    // getMidiNoteName(noteNumber, useSharps, includeOctave, padWithSpaces)
    juce::String noteName = juce::MidiMessage::getMidiNoteName (midiNote, true, true, 3);

    // Thread-safe update of lastDetectedNote:
    {
        const juce::SpinLock::ScopedLockType sl (noteLock);
        lastDetectedNote = noteName;
        DBG("note: " << noteName);
    }

}