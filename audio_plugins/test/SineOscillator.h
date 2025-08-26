#pragma once 

class SineOscillator
{
    public:
        SineOscillator() = default;

        void prepare(double sampleRate);
        void setFrequency(double frequency);
        double getNextSample();

    private:
        double sampleRate = 440.0;
        double frequency = 440.0;
        double phase = 0.0;
        double phaseIncrement;

};