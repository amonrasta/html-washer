#!/usr/bin/env python3
"""
HTML Washer class for cleaning HTML content in CSV files.
Now uses lxml.html.clean for local, fast, and dependency-free cleaning.
"""

import csv
import pandas as pd
import time
import os
import re
from typing import Optional, Callable, Dict, List

# LXML IMPORTS
import lxml.html
from lxml.html.clean import Cleaner


# --- HELPER FUNCTION FOR ROBUST UNWRAPPING ---
def unwrap_elements(doc, tag_name):
    """
    Remove specified tags while preserving their content, correctly handling
    text nodes and tail text using lxml's ElementTree API.
    """
    for element in doc.xpath(f".//{tag_name}"):
        parent = element.getparent()
        if parent is not None:
            # Get the position of the element
            try:
                element_index = list(parent).index(element)
            except ValueError:
                # Element was likely modified or removed in a previous iteration
                continue

            # Move all children of the element to its parent
            for child in reversed(list(element)):
                parent.insert(element_index + 1, child)

            # Move text content if any
            if element.text:
                if element_index > 0:
                    prev_elem = parent[element_index - 1]
                    prev_elem.tail = (prev_elem.tail or "") + element.text
                else:
                    parent.text = (parent.text or "") + element.text

            # Move tail text if any
            if element.tail:
                if element_index < len(parent) - 1:
                    next_elem = parent[element_index]
                    # Handle the case where the inserted child has no .text property
                    if hasattr(next_elem, "text"):
                        next_elem.text = element.tail + (next_elem.text or "")
                    else:
                        next_elem.tail = element.tail + (next_elem.tail or "")

                else:
                    # Last element, add to parent's text or previous sibling's tail
                    if element_index > 0:
                        prev_elem = parent[element_index - 1]
                        prev_elem.tail = (prev_elem.tail or "") + element.tail
                    else:
                        parent.text = (parent.text or "") + element.tail

            # Remove the element
            parent.remove(element)


# --- LXML CLEANING FUNCTION ---
def lxml_wash_html(html_input: str) -> str:
    """
    Cleans an HTML string using lxml.html.clean to remove unwanted
    formatting, scripts, styles, and specific tags.
    """
    if not html_input:
        return ""

    # --- 1. Configure the Cleaner (Strict Attribute and Fluff Removal) ---
    cleaner = Cleaner(
        scripts=True,
        javascript=True,
        comments=True,
        style=True,  # Remove <style> tags
        inline_style=True,  # Remove 'style' attributes
        links=True,  # Remove <link> tags
        embedded=True,  # Remove embedded objects (iframe, flash, etc.)
        forms=True,  # Remove <form> tags
        annoying_tags=True,  # Remove <blink>, <marquee>
        remove_tags=["br"],  # Remove <br> tags
        # --- CRITICAL: Remove all attributes (class, id, style, etc.) ---
        safe_attrs_only=True,
        safe_attrs=frozenset([]),
        # --- Allow structural and data tags, but NO div/span to force unwrap ---
        allow_tags=[
            "p",
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "ul",
            "ol",
            "li",
            "b",
            "i",
            "strong",
            "em",
            "table",
            "tbody",
            "tr",
            "th",
            "td",
            "a",
        ],
        remove_unknown_tags=False,
        kill_tags=set(),
    )

    # --- 2. Parse and Clean ---
    try:
        # Wrap in <div> to handle fragments
        root = lxml.html.fragment_fromstring(
            f"<div>{html_input}</div>", create_parent=True
        )
    except Exception:
        return ""

    # Apply the general cleaning rules (removes attributes, scripts, styles, etc.)
    cleaner(root)

    # --- 3. Custom Post-Cleaning for Tags (Using the robust unwrap function) ---

    # Unwrap div and span tags using the helper function
    unwrap_elements(root, "div")
    unwrap_elements(root, "span")

    # Explicitly remove <img> tags
    for img in root.xpath("//img"):
        parent = img.getparent()
        if parent is not None:
            parent.remove(img)

    # --- 4. Serialize and Final String Cleanup ---
    cleaned_content = lxml.html.tostring(
        root, encoding="utf-8", pretty_print=False
    ).decode("utf-8")

    # Remove the surrounding <div> tags created in step 2
    if cleaned_content.startswith("<div>\n") and cleaned_content.strip().endswith(
        "</div>"
    ):
        # Slices off the initial '<div>\n' and final '\n</div>\n'
        cleaned_content = cleaned_content[6:-7].strip()

    # Final string cleanup: Remove empty paragraphs using regex
    cleaned_content = re.sub(r"<p>\s*</p>", "", cleaned_content)

    return cleaned_content


class HTMLWasher:
    """
    A class to clean HTML content in CSV files using the local lxml method.
    """

    def __init__(
        self,
        progress_callback: Optional[Callable[[str], None]] = None,
        # API related parameters kept for compatibility but are now vestigial
        delay_between_requests: float = 0.0,
        batch_size: int = 1,
        remove_images: bool = True,
    ):
        """
        Initialize the HTML Washer.

        Args:
            progress_callback: Optional callback function for progress updates
        """
        self.progress_callback = progress_callback
        self.remove_images = remove_images

    def log(self, message: str) -> None:
        if self.progress_callback:
            self.progress_callback(message)
        else:
            print(message)

    def wash_html(self, html_content: str) -> str:
        """
        Cleans a single block of HTML content using the local lxml cleaner.
        This replaces the old API call logic.
        """
        return lxml_wash_html(html_content)

    def wash_descriptions(
        self, input_csv: str, output_csv: str, description_column: str
    ) -> bool:
        """
        Reads input CSV, cleans HTML in the specified column, and writes to output CSV.
        """
        try:
            self.log(f"Reading input CSV: {input_csv}")
            with open(input_csv, "r", newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                data = list(reader)

        except FileNotFoundError:
            self.log(f"Error: Input file not found at {input_csv}")
            return False
        except Exception as e:
            self.log(f"Error reading CSV: {e}")
            return False

        if not data:
            self.log("Input CSV is empty.")
            return True

        self.log(f"Found {len(data)} rows to process.")

        # Add the new 'descripcion_washed' column to headers
        fieldnames = reader.fieldnames + [description_column + "_washed"]

        processed_count = 0

        for row in data:
            original_html = row.get(description_column, "")

            if original_html:
                try:
                    # Call the new local cleaning method
                    cleaned_html = self.wash_html(original_html)
                    row[description_column + "_washed"] = cleaned_html
                    processed_count += 1
                except Exception as e:
                    self.log(
                        f"  Error cleaning row for {row.get('modelo', 'unknown')}: {e}"
                    )
                    row[description_column + "_washed"] = (
                        original_html  # Keep original on failure
                    )
            else:
                row[description_column + "_washed"] = ""

        self.log(f"Writing output CSV: {output_csv}")
        # Ensure the column used for the loop is deleted before writing
        self.remove_original_description_column(data, description_column)

        try:
            with open(output_csv, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(data)

            self.log(f"Successfully cleaned and saved {processed_count} descriptions.")
            return True

        except Exception as e:
            self.log(f"Error writing output CSV: {e}")
            return False

    def remove_original_description_column(
        self, data: List[Dict], description_column: str
    ):
        """Removes the original description column from the data dictionary list."""
        for row in data:
            if description_column in row:
                del row[description_column]
        self.log(f"Deleted original column: '{description_column}'")

    def close(self):
        """No session to close for the local lxml implementation."""
        pass


def main():
    """Command line interface for the HTML washer."""
    import argparse

    parser = argparse.ArgumentParser(description="Clean HTML descriptions in CSV files")
    parser.add_argument("input_csv", help="Path to input CSV file")
    parser.add_argument("output_csv", help="Path to output CSV file")
    parser.add_argument(
        "--column",
        default="descripcion",
        help="Name of the column containing HTML descriptions (default: descripcion)",
    )
    # Vestigial arguments kept for compatibility with the command line interface
    parser.add_argument(
        "--delay",
        type=float,
        default=0.0,
        help="Delay between API requests in seconds (now unused)",
    )
    parser.add_argument(
        "--no-remove-images",
        action="store_true",
        help="Disable automatic image removal (images are always removed by lxml)",
    )

    args = parser.parse_args()

    # Pass vestigial arguments to the constructor for compatibility
    washer = HTMLWasher(
        delay_between_requests=args.delay, remove_images=not args.no_remove_images
    )
    try:
        success = washer.wash_descriptions(args.input_csv, args.output_csv, args.column)
        if success:
            print("\nHTML cleaning complete.")
        else:
            print("\nHTML cleaning failed.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        washer.close()


if __name__ == "__main__":
    main()
