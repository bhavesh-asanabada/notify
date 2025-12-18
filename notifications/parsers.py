import re
import phonenumbers
from typing import List, Dict, Tuple
from phonenumbers import NumberParseException


class EventDescriptionParser:
    """
    Parses structured notification fields from calendar event descriptions.
    Supports formats like: notify.phone[+1234567890, +9876543210]
    """

    # Regex pattern to match notify.field[value] format
    FIELD_PATTERN = re.compile(r'notify\.(\w+)\[(.*?)\]', re.IGNORECASE)

    def parse(self, description: str) -> Dict[str, any]:
        """
        Parse all notify.* fields from event description.

        Args:
            description: The event description text

        Returns:
            Dictionary with parsed fields and any errors encountered
        """
        if not description:
            return {'phones': [], 'errors': []}

        result = {
            'phones': [],
            'errors': []
        }

        # Extract all notify.* fields
        fields = self._extract_fields(description)

        # Process phone numbers
        if 'phone' in fields:
            phones, errors = self._parse_phone_numbers(fields['phone'])
            result['phones'] = phones
            result['errors'].extend(errors)

        return result

    def _extract_fields(self, description: str) -> Dict[str, str]:
        """
        Extract all notify.* fields from description using regex.

        Args:
            description: The event description text

        Returns:
            Dictionary mapping field names to their values
        """
        fields = {}

        for match in self.FIELD_PATTERN.finditer(description):
            field_name = match.group(1).lower()
            field_value = match.group(2).strip()

            # For duplicate fields, append values (support both formats)
            if field_name in fields:
                fields[field_name] += f",{field_value}"
            else:
                fields[field_name] = field_value

        return fields

    def _parse_phone_numbers(self, phone_string: str) -> Tuple[List[str], List[Dict]]:
        """
        Parse and validate phone numbers from comma-separated string.

        Args:
            phone_string: Comma-separated phone numbers

        Returns:
            Tuple of (valid_phones, errors)
            valid_phones: List of validated E.164 formatted phone numbers
            errors: List of error dictionaries for invalid numbers
        """
        valid_phones = []
        errors = []

        # Split by comma and clean whitespace
        raw_numbers = [num.strip()
                       for num in phone_string.split(',') if num.strip()]

        for raw_number in raw_numbers:
            try:
                # Parse the phone number (accepts international format)
                parsed = phonenumbers.parse(raw_number, None)

                # Validate the number
                if phonenumbers.is_valid_number(parsed):
                    # Format to E.164 (e.g., +14155552671)
                    e164_number = phonenumbers.format_number(
                        parsed,
                        phonenumbers.PhoneNumberFormat.E164
                    )

                    # Check if it's a mobile number (WhatsApp only works with mobile)
                    number_type = phonenumbers.number_type(parsed)
                    if number_type in [
                        phonenumbers.PhoneNumberType.MOBILE,
                        phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE
                    ]:
                        valid_phones.append(e164_number)
                    else:
                        errors.append({
                            'type': 'validation',
                            'field': 'notify.phone',
                            'value': raw_number,
                            'message': f'Number {raw_number} is not a mobile number'
                        })
                else:
                    errors.append({
                        'type': 'validation',
                        'field': 'notify.phone',
                        'value': raw_number,
                        'message': f'Invalid phone number: {raw_number}'
                    })

            except NumberParseException as e:
                errors.append({
                    'type': 'parsing',
                    'field': 'notify.phone',
                    'value': raw_number,
                    'message': f'Failed to parse phone number: {str(e)}'
                })
            except Exception as e:
                errors.append({
                    'type': 'parsing',
                    'field': 'notify.phone',
                    'value': raw_number,
                    'message': f'Unexpected error: {str(e)}'
                })

        return valid_phones, errors

    def extract_phone_numbers_only(self, description: str) -> List[str]:
        """
        Convenience method to extract only valid phone numbers.

        Args:
            description: The event description text

        Returns:
            List of validated E.164 formatted phone numbers
        """
        result = self.parse(description)
        return result['phones']


# Singleton instance for easy import
parser = EventDescriptionParser()
