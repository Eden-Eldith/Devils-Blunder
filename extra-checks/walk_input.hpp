#pragma once
#include <cstdint>
#include <fstream>
#include <string>
#include <vector>

// One table consists of six header words, four right actions, the stabiliser
// generator acting on the left, and two parity columns. Validate every index
// before allocating the large cycle arrays or following an orbit.
namespace tile_input {
using Word = std::uint32_t;
constexpr Word corners = 29160, edges = 5040;

inline bool read(const std::string& file, std::vector<Word>& data) {
    constexpr Word stride = corners + edges;
    data.resize(6 + 6*stride);
    std::ifstream in(file, std::ios::binary);
    if (!in.read(reinterpret_cast<char*>(data.data()), data.size()*sizeof(Word)) ||
        in.peek() != EOF || data[0] != corners || data[1] != edges ||
        data[2] >= corners || data[3] >= edges || data[5] >= 4) return false;
    const Word order = data[4];
    if (order != 1 && order != 3 && order != 5) return false;
    for (Word offset : {Word(0), corners}) {
        const Word size = offset ? edges : corners;
        const Word *right = data.data()+6+offset, *left = right+4*stride;
        const Word *parity = left+stride;
        if (parity[data[offset ? 3 : 2]] != 0) return false;
        for (Word x = 0; x < size; ++x) {
            if (parity[x] > 1 || left[x] >= size || parity[x] != parity[left[x]]) return false;
            Word y = x, period = offset ? 1 : order;
            for (Word k = 1; k <= period; ++k) {
                y = left[y];
                if (y >= size || (y == x) != (k == period)) return false;
            }
            for (Word g = 0; g < 4; ++g) {
                const Word *turn = right+g*stride;
                Word z = turn[x];
                if (z >= size || parity[z] == parity[x] ||
                    right[(g^1)*stride+z] != x || turn[left[x]] != left[z]) return false;
            }
        }
    }
    return true;
}
} // namespace tile_input
