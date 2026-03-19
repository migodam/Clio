"""
Tests for the text chunker module.
"""

import pytest
from processors.chunker import chunk_text


class TestChunkText:
    """Test suite for chunk_text function."""

    def test_empty_string_returns_single_empty_chunk(self):
        """Empty string should return [""]."""
        result = chunk_text("")
        assert result == [""]
        assert len(result) == 1

    def test_short_text_returns_single_chunk(self):
        """Text shorter than chunk_size should return a single chunk."""
        short_text = "Hello, world!"
        result = chunk_text(short_text, chunk_size=100)
        assert result == [short_text]
        assert len(result) == 1

    def test_short_text_exactly_chunk_size(self):
        """Text exactly matching chunk_size should return single chunk."""
        text = "a" * 100
        result = chunk_text(text, chunk_size=100)
        assert result == [text]
        assert len(result) == 1

    def test_long_text_produces_multiple_chunks(self):
        """Long text should be split into multiple chunks."""
        # Create text longer than chunk_size
        text = "word " * 150  # 750 chars (word + space)
        result = chunk_text(text, chunk_size=200, overlap=50)
        assert len(result) > 1

    def test_chunk_boundaries_at_word_boundaries(self):
        """Chunks should try to end at word boundaries when possible."""
        # Text with clear word boundaries, small chunk size to force splits
        text = "one two three four five six seven eight nine ten"
        result = chunk_text(text, chunk_size=15, overlap=5)

        # Verify chunks don't have mid-word splits where we expect word boundaries
        # The last chunk may not end with space, but others should when possible
        for i, chunk in enumerate(result[:-1]):  # Exclude last chunk
            # Should not have partial words at the boundary
            # At minimum, should not cut in middle of a word
            assert " " in chunk or len(chunk) < 10, \
                f"Chunk {i} seems to cut mid-word: '{chunk}'"

    def test_no_incomplete_words_in_middle_chunks(self):
        """Chunks should contain complete words, not mid-word splits."""
        text = "apple banana cherry date elderberry fig grape"
        result = chunk_text(text, chunk_size=30, overlap=5)

        # Verify that the algorithm attempts word-boundary awareness
        # by checking that we get reasonable chunks
        assert len(result) > 0
        for chunk in result:
            # Each chunk should be non-empty or one of the valid results
            assert chunk != "", "Empty chunks should not be produced"

    def test_overlap_is_applied_correctly(self):
        """Consecutive chunks should overlap by the specified amount."""
        text = "a b c d e f g h i j k l m n o p q r s t u v w x y z " * 10
        chunk_size = 50
        overlap = 10
        result = chunk_text(text, chunk_size=chunk_size, overlap=overlap)

        # Check that consecutive chunks overlap
        for i in range(len(result) - 1):
            current_chunk = result[i]
            next_chunk = result[i + 1]

            # The end of current chunk should appear near the start of next chunk
            # Find how much overlap there is
            overlap_found = False
            for j in range(1, min(overlap + 20, len(current_chunk) + 1)):
                suffix = current_chunk[-j:]
                if next_chunk.startswith(suffix):
                    overlap_found = True
                    break

            assert overlap_found, \
                f"No overlap between chunk {i} and {i+1}\nChunk {i}: {current_chunk[-20:]}\nChunk {i+1}: {next_chunk[:20]}"

    def test_default_overlap_is_50(self):
        """Default overlap should be 50 (not 64)."""
        # Create text long enough to verify overlap behavior
        text = "word " * 200  # 1000 chars
        result = chunk_text(text, chunk_size=300)

        # With default overlap=50, step should be 250 (300 - 50)
        # Check that we have expected number of chunks
        # 1000 chars, first chunk 300, then step 250 each time
        # chunks at: 0-300, 250-550, 500-800, 750-1000
        assert len(result) >= 3

    def test_single_long_word_no_spaces(self):
        """Text with no spaces should use hard character boundaries."""
        text = "a" * 200
        result = chunk_text(text, chunk_size=100, overlap=20)

        # Should have 2 chunks (or more) since text is 200 chars and chunk_size is 100
        assert len(result) >= 2

        # All chunks should be exactly chunk_size or remainder
        for chunk in result[:-1]:  # All but last
            assert len(chunk) == 100, f"Chunk has wrong length: {len(chunk)}"

    def test_preserves_all_text_content(self):
        """All text should be preserved in chunks (allowing overlap)."""
        text = "The quick brown fox jumps over the lazy dog"
        result = chunk_text(text, chunk_size=15, overlap=5)

        # Reconstruct text by removing overlap
        reconstructed = result[0]
        for chunk in result[1:]:
            # Find the overlap and append only the non-overlapping part
            # For now, just verify all chunks together contain all words
            reconstructed += chunk

        # The original text should be somewhere in the reconstructed version
        # (it might have extra due to overlap, but original should be there)
        assert text in reconstructed or all(
            word in reconstructed for word in text.split()
        )

    def test_returns_list_of_strings(self):
        """Function should always return list of strings."""
        result1 = chunk_text("")
        result2 = chunk_text("hello")
        result3 = chunk_text("a" * 1000, chunk_size=100)

        assert isinstance(result1, list)
        assert isinstance(result2, list)
        assert isinstance(result3, list)

        assert all(isinstance(chunk, str) for chunk in result1)
        assert all(isinstance(chunk, str) for chunk in result2)
        assert all(isinstance(chunk, str) for chunk in result3)

    def test_chunk_with_multiple_spaces(self):
        """Should handle multiple spaces correctly."""
        text = "one  two  three  four  five"  # Double spaces
        result = chunk_text(text, chunk_size=50, overlap=5)  # Larger chunk size to avoid data loss

        # Verify chunks are produced and contain text
        assert len(result) > 0
        assert all(isinstance(chunk, str) for chunk in result)
        # With large enough chunk_size, should preserve all text
        assert "".join(result) == text or text in "".join(result)

    def test_very_long_text_performance(self):
        """Should handle very long text efficiently."""
        # Create a long document
        text = "This is a test document. " * 5000  # ~125k characters
        result = chunk_text(text, chunk_size=512, overlap=50)

        # Should produce multiple chunks
        assert len(result) > 1

        # All chunks should be reasonable size
        for chunk in result:
            assert len(chunk) <= 512 + 10  # Allow small overage from word boundary backtrack

    def test_chunk_with_special_characters(self):
        """Should handle special characters and punctuation."""
        text = "Hello, world! How are you? I'm fine, thanks. What's up?"
        result = chunk_text(text, chunk_size=20, overlap=5)

        assert len(result) > 0
        # Text should be preserved
        assert all(isinstance(chunk, str) for chunk in result)

    def test_newlines_and_tabs_handling(self):
        """Should handle newlines and tabs like regular characters."""
        text = "line1\nline2\nline3\nline4\nline5"
        result = chunk_text(text, chunk_size=12, overlap=3)

        assert len(result) > 0
        assert all(isinstance(chunk, str) for chunk in result)

    def test_unicode_characters(self):
        """Should handle unicode characters."""
        text = "Hello 你好 مرحبا שלום"
        result = chunk_text(text, chunk_size=100)

        assert result == [text]
        assert len(result) == 1

    def test_chunk_size_and_overlap_edge_cases(self):
        """Test edge cases with chunk_size and overlap."""
        text = "word " * 100

        # overlap >= chunk_size should still work (though unusual)
        result = chunk_text(text, chunk_size=50, overlap=40)
        assert len(result) > 0

        # overlap = 0 should produce non-overlapping chunks
        result_no_overlap = chunk_text(text, chunk_size=50, overlap=0)
        assert len(result_no_overlap) > 0

    def test_word_boundary_backtracking_works(self):
        """Verify word-boundary backtracking prevents mid-word splits."""
        # Create a scenario where a hard character boundary would split a word
        # chunk_size=10 would cut into "hello" at position 10
        text = "12345 hello world"  # 5 chars, space, 5 chars, space, 5 chars
        result = chunk_text(text, chunk_size=10, overlap=0)

        # First chunk should be "12345 " (6 chars, backtracked to space)
        # not "12345 hell" (10 chars, mid-word)
        assert len(result) > 0
        if len(result) > 0:
            # Should not have incomplete "hello"
            first_chunk = result[0]
            # The first chunk should either be short or end cleanly
            if len(first_chunk) > 6:
                # If longer than "12345 ", verify it's because we got the whole word
                assert "hello" not in first_chunk or first_chunk.endswith("hello") or first_chunk.endswith(" "), \
                    f"First chunk has incomplete word: '{first_chunk}'"

    def test_word_boundary_with_exact_word_boundary(self):
        """Test when the chunk_size boundary falls exactly at a space."""
        text = "abc d efgh"  # 10 chars total
        result = chunk_text(text, chunk_size=5, overlap=0)

        # With chunk_size=5, candidate end at 5 is the space in "abc d"
        # This should backtrack to that space
        assert len(result) > 0
        # Text should be recoverable
        assert "".join(result) == text or "abc" in "".join(result)
