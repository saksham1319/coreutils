"""Construct tiny GNU message catalogs for localization tests."""
import struct


def make_catalog(messages, endian='<'):
    keys = sorted(messages)
    originals = [key.encode() for key in keys]
    translations = [messages[key].encode() for key in keys]
    count = len(keys)
    orig_offset = 28
    trans_offset = orig_offset + 8 * count
    cursor = trans_offset + 8 * count
    originals_table, translations_table, data = [], [], bytearray()
    for value in originals:
        originals_table.append((len(value), cursor + len(data)))
        data.extend(value + b'\0')
    for value in translations:
        translations_table.append((len(value), cursor + len(data)))
        data.extend(value + b'\0')
    header = struct.pack(endian + '7I', 0x950412de, 0, count, orig_offset,
                         trans_offset, 0, 0)
    tables = b''.join(struct.pack(endian + '2I', *entry)
                      for entry in originals_table + translations_table)
    return header + tables + data
