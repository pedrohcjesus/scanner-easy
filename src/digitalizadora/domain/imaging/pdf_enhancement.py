from dataclasses import dataclass

MINIMUM_LEVEL = 0
MAXIMUM_LEVEL = 100


@dataclass(frozen=True)
class PdfEnhancement:
    """How much contrast and how much sharpness a page gets when it goes into a PDF; a JPG never gets either.

    Each level runs from 0 (nothing) to 100 (the strongest touch) and they are independent: the user may want
    one, both or neither.
    """

    contrast_level: int = MINIMUM_LEVEL
    sharpness_level: int = MINIMUM_LEVEL

    def __post_init__(self) -> None:
        for name, level in (("contrast_level", self.contrast_level), ("sharpness_level", self.sharpness_level)):
            if not MINIMUM_LEVEL <= level <= MAXIMUM_LEVEL:
                raise ValueError(f"{name} must be between {MINIMUM_LEVEL} and {MAXIMUM_LEVEL}, not {level}")

    @property
    def is_active(self) -> bool:
        return self.contrast_level > MINIMUM_LEVEL or self.sharpness_level > MINIMUM_LEVEL


NO_PDF_ENHANCEMENT = PdfEnhancement()
