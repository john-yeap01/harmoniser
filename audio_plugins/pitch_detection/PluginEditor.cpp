#include "PluginProcessor.h"
#include "PluginEditor.h"

//==============================================================================
AudioPluginAudioProcessorEditor::AudioPluginAudioProcessorEditor (AudioPluginAudioProcessor& p)
    : AudioProcessorEditor (&p), processorRef (p)
{
    juce::ignoreUnused (processorRef);
    // Make sure that before the constructor has finished, you've set the
    // editor's size to whatever you need it to be.
    setSize (400, 300);
    startTimerHz (30);  // repaint ~30 times a second
}

AudioPluginAudioProcessorEditor::~AudioPluginAudioProcessorEditor()
{
}

//==============================================================================
void AudioPluginAudioProcessorEditor::paint (juce::Graphics& g)
{
    // background
    g.fillAll (getLookAndFeel()
                   .findColour (juce::ResizableWindow::backgroundColourId));

    // fetch note under lock
    juce::String noteToDraw;
    {
        const juce::SpinLock::ScopedLockType sl (processorRef.noteLock);
        noteToDraw = processorRef.lastDetectedNote;
    }

    // draw in big font
    g.setColour (juce::Colours::white);
    g.setFont (48.0f);
    g.drawFittedText (noteToDraw,
                      getLocalBounds(),
                      juce::Justification::centred,
                      1);
}

void AudioPluginAudioProcessorEditor::resized()
{
    // This is generally where you'll want to lay out the positions of any
    // subcomponents in your editor..
}
