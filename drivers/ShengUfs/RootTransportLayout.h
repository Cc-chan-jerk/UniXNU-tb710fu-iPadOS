// SPDX-License-Identifier: BSD-2-Clause-Patent
enum : uint32_t {
  kUcdOffset = 4096,
  kRspOffset = 512,
  kPrdtOffset = 1024,
  kDataOffset = 8192,
  // TB710FU: 64 KiB transfer window keeps NativeUfs' GPT scratch out of the
  // native __DATA range that the fileset layout must fit below retained kexts.
  kDataMax = 65536,
  kDmaBytes = kDataOffset + kDataMax,
};
