#include "SineOscillator.h"
#include <cmath>


const double pi = 3.1415926535;

void SineOscillator::prepare(double sampleRate){
    this->sampleRate = sampleRate;
    this->phaseIncrement = 2* pi * frequency / sampleRate;
}


void SineOscillator::setFrequency(double frequency){
    this->frequency = frequency;
}


double SineOscillator::getNextSample(){
    double current = std::sin(this->phase);
    this->phase += phaseIncrement;
    if (this->phase >  2* pi) {
        this->phase -= 2*pi;
    }
    return current;
}