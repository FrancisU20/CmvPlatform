class EnrollmentStalledError(Exception):
    def __init__(self, process_reference: str) -> None:
        super().__init__(process_reference)
        self.process_reference = process_reference
