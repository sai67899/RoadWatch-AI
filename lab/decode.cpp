// Offline argmax for one contiguous float32 [4,32,32] output.
#include <array>
#include <fstream>
#include <iostream>
#ifdef __CUDACC__
#include <cuda_runtime.h>
#define BOTH __host__ __device__
#else
#define BOTH
#endif
constexpr int N = 32*32;
BOTH unsigned char classify(const float* z, int i) {
    int c = z[i+N] > z[i] ? 1 : 0;
    return z[i+2*N] > z[i+c*N] ? 2 : c;
}
#ifdef __CUDACC__
__global__ void decode(const float* z, unsigned char* labels) {
    int i = blockDim.x*blockIdx.x + threadIdx.x;
    if (i < N) labels[i] = classify(z, i);
}
#define CHECK(call) if ((call) != cudaSuccess) return 3
#endif
int main(int argc, char** argv) {
    if (argc != 3) return 1;
    std::array<float, 4*N> input;
    std::array<unsigned char, N> output;
    std::ifstream in(argv[1], std::ios::binary);
    if (!in.read(reinterpret_cast<char*>(input.data()), sizeof(input)) || in.peek()!=EOF) return 2;
#ifdef __CUDACC__
    float* z;
    unsigned char* labels;
    CHECK(cudaMalloc(&z, sizeof(input)));
    CHECK(cudaMalloc(&labels, N));
    CHECK(cudaMemcpy(z, input.data(), sizeof(input), cudaMemcpyHostToDevice));
    decode<<<4,256>>>(z, labels);
    CHECK(cudaGetLastError());
    CHECK(cudaMemcpy(output.data(), labels, N, cudaMemcpyDeviceToHost));
    CHECK(cudaFree(z));
    CHECK(cudaFree(labels));
#else
    for (int i=0; i<N; ++i) output[i] = classify(input.data(),i);
#endif
    std::ofstream out(argv[2], std::ios::binary);
    out.write(reinterpret_cast<char*>(output.data()), N);
    return out.good() ? 0 : 4;
}
