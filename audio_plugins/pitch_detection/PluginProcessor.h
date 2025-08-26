#pragma once

#include <juce_audio_processors/juce_audio_processors.h>

//==============================================================================
class AudioPluginAudioProcessor final : public juce::AudioProcessor
{
public:
    //==============================================================================
    AudioPluginAudioProcessor();
    ~AudioPluginAudioProcessor() override;

    //==============================================================================
    void prepareToPlay (double sampleRate, int samplesPerBlock) override;
    void releaseResources() override;

    bool isBusesLayoutSupported (const BusesLayout& layouts) const override;

    void processBlock (juce::AudioBuffer<float>&, juce::MidiBuffer&) override;
    using AudioProcessor::processBlock;

    //==============================================================================
    juce::AudioProcessorEditor* createEditor() override;
    bool hasEditor() const override;

    //==============================================================================
    const juce::String getName() const override;

    bool acceptsMidi() const override;
    bool producesMidi() const override;
    bool isMidiEffect() const override;
    double getTailLengthSeconds() const override;

    //==============================================================================
    int getNumPrograms() override;
    int getCurrentProgram() override;
    void setCurrentProgram (int index) override;
    const juce::String getProgramName (int index) override;
    void changeProgramName (int index, const juce::String& newName) override;

    //==============================================================================
    void getStateInformation (juce::MemoryBlock& destData) override;
    void setStateInformation (const void* data, int sizeInBytes) override;

// ——— Last detected note for GUI ———
    juce::String        lastDetectedNote;
    juce::SpinLock      noteLock;   // lightweight lock for thread safety

private:
// ——— Core DSP parameters ———
    double       sr { 44100.0 };        // current sample rate (Hz)
    int          N  { 0 };              // analysis frame length (samples)
    int          hopSize { 0 };         // how many samples between analyses
    int          minLag { 0 };          // smallest lag to check (samples)
    int          maxLag { 0 };          // largest lag to check (samples)

    // ——— Circular buffer for rolling input ———
    juce::AudioBuffer<float> circularBuffer;

    // ——— Window function for reducing edge artifacts ———
    std::vector<float>       window;

    // ——— State for walking through the buffer ———
    int writePos               { 0 };
    int samplesSinceLastAnalysis { 0 };

    
    

    void analyseFrame();

    //==============================================================================
    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR (AudioPluginAudioProcessor)
};
