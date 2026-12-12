import { Dropdown, DropdownOption } from './Dropdown';

type TagFilterProps = {
  tags: string[];
  value: string | null;
  onChange: (next: string | null) => void;
};

export function TagFilter({ tags, value, onChange }: TagFilterProps) {
  if (tags.length === 0) {
    return null;
  }

  const options: DropdownOption[] = [
    { value: '', label: 'All tags' },
    ...tags.map((tag) => ({ value: tag, label: tag })),
  ];

  return (
    <Dropdown
      label="Tag"
      options={options}
      value={value ?? ''}
      onChange={(next) => onChange(next === '' ? null : next)}
    />
  );
}