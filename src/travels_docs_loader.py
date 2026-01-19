import glob
import os
from typing import List

import tiktoken
from langchain_classic.document_loaders.base import BaseLoader
from langchain_classic.schema import Document
from langchain_classic.text_splitter import Language, MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter


def num_tokens_from_string(string: str, encoding_name: str = "cl100k_base") -> int:
    """Returns the number of tokens in a text string."""
    encoding = tiktoken.get_encoding(encoding_name)
    num_tokens = len(encoding.encode(string))
    return num_tokens


class TravelsDocsLoader(BaseLoader):
    """A loader for the Travels documentation stored in markdown files."""

    def __init__(self, path: str) -> None:
        """Initialize the loader.

        Args:
            path (str): Path to the folder containing the markdown files.
        """
        self.path = path

    def load(self) -> List[Document]:
        """Load the documents.

        Returns:
            List[Document]: A list of documents.
        """
        docs = []
        # Ensure path exists
        if not os.path.exists(self.path):
            raise FileNotFoundError(f"The path {self.path} does not exist.")

        # Find all markdown files in the directory
        markdown_files = glob.glob(os.path.join(self.path, "*.md"))

        md_header_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=[
                ("#", "Header 1"),
                ("##", "Header 2"),
            ]
        )

        text_splitter = RecursiveCharacterTextSplitter.from_language(
            language=Language.MARKDOWN,
            chunk_size=1000, 
            chunk_overlap=50,
            length_function=num_tokens_from_string,
        )

        for file_path in markdown_files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                
                # Extract filename as metadata or use full path
                base_metadata = {"source": file_path, "filename": os.path.basename(file_path)}
                
                # First split by headers (returns Documents)
                header_splits = md_header_splitter.split_text(content)

                # Then split using RecursiveCharacterTextSplitter (expects Documents)
                splits = text_splitter.split_documents(header_splits)
                
                # Merge metadata
                final_splits = [
                    Document(
                        page_content=split.page_content,
                        metadata={
                            **split.metadata,
                            **base_metadata,
                        },
                    )
                    for split in splits
                ]
                
                docs.extend(final_splits)
            except Exception as e:
                print(f"Error loading file {file_path}: {e}")
        
        return docs
