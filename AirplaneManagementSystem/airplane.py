import pandas as pd
from Hour import Hour

ASSET_TYPES = ['Aircraft', 'Airplane', 'Assembly', 'Component']


class Asset:

    fixed_assets = pd.DataFrame(columns=['serial_no', 'name', 'asset_type', 'hour', 'cycle', 'days'])
    
    def __init__(self) -> None:
        """
        Initialize the variables
        """
        pass
    
    @staticmethod
    def _is_valid(fields) -> bool:
        """
        Checks the types and formats of the given fields
        """
        for field in ('serial_no', 'name'):
            if field in fields and not isinstance(fields[field], str):
                print(f"Error: '{field}' should be a string")
                return False
        
        if 'asset_type' in fields and fields['asset_type'] not in ASSET_TYPES:
            print(f"Error: 'asset_type' should be one of {', '.join(ASSET_TYPES)}")
            return False
        
        if 'hour' in fields and not isinstance(fields['hour'], Hour):
            print("Error: 'hour' should be an Hour")
            return False
        
        for field in ('cycle', 'days'):
            if field in fields and not isinstance(fields[field], int):
                print(f"Error: '{field}' should be an integer")
                return False
        
        return True
    
    def create(self, **kwargs) -> pd.DataFrame:
        """
        Creates a new fixed asset
        """
        # Validate required fields
        required_fields = ['serial_no', 'name', 'asset_type', 'hour', 'cycle', 'days']
        for field in required_fields:
            if field not in kwargs:
                print(f"Error: Missing required field '{field}'")
                return 
        
        if not self._is_valid(kwargs):
            return
        
        if kwargs['serial_no'] in Asset.fixed_assets['serial_no'].values:
            print(f"Error: serial no '{kwargs['serial_no']}' already exists")
            return
        
        Asset.fixed_assets = pd.concat(
            [Asset.fixed_assets, pd.DataFrame([kwargs], columns=required_fields)], ignore_index=True
        )
        Asset.read()
    
    def update(self, **kwargs):
        """
        Updates an existing fixed asset. Only the given fields change.
        """
        if 'serial_no' not in kwargs:
            print("Error: 'serial_no' not defined")
            return
        serial_no = str(kwargs.pop('serial_no'))
        
        unknown = [field for field in kwargs if field not in Asset.fixed_assets.columns]
        if unknown:
            print(f"Error: Unknown field '{unknown[0]}'")
            return
        
        # Hours may also be given as 'HH:MM'
        if isinstance(kwargs.get('hour'), str):
            try:
                kwargs['hour'] = Hour.from_string(kwargs['hour'])
            except ValueError:
                print("Error: 'hour' should look like '120:30'")
                return
        
        if not self._is_valid(kwargs):
            return
        
        matches = Asset.fixed_assets.index[Asset.fixed_assets['serial_no'] == serial_no]
        if matches.empty:
            print(f"Error: No asset with serial no '{serial_no}'")
            return
        
        if not kwargs:
            print("Nothing to update.")
            return
        
        for field, value in kwargs.items():
            Asset.fixed_assets.at[matches[0], field] = value
        print("Asset updated successfully!")
        Asset.read()
    
    @classmethod
    def read(cls, **kwargs):
        """
        Reads the details of a fixed asset
        """
        
        print(cls.fixed_assets.to_markdown())

    def _delete(self, serial_no = None):
        """
        Deletes the record of a fixed asset
        """
        if not isinstance(serial_no, str | None):
            print("Error: 'serial_no' should be a string")
            return
        
        if not Asset.fixed_assets.empty:
            
            if serial_no:
                try:
                    asset_index = Asset.fixed_assets[Asset.fixed_assets['serial_no'] == serial_no].index
                    Asset.fixed_assets.drop([asset_index[0]], inplace=True)
                    Asset.read()

                except IndexError:
                    print("Invalid input. Please enter a valid Serial no.")
            
            else:
                Asset.read()
                index_no = input("Enter the Index no of the asset to delete: ")
                try:
                    index_no = int(index_no)
                    if index_no in self.fixed_assets.index:
                        asset_serial_no = self.fixed_assets.loc[index_no, 'serial_no']
                        self.fixed_assets.drop(index_no, inplace=True)
                        print(f"Asset with serial no '{asset_serial_no}' has been deleted successfully!")
                    else:
                        print("Invalid index no.")
                except ValueError:
                    print("Invalid input. Please enter a valid index no.")
        else:
            print("No assets found.")


if __name__ == "__main__":
    a = Asset()
    a.create(
        serial_no='9N-DEMO',
        name='9N-DEMO',
        asset_type='Airplane',
        hour = Hour.from_string('120:00'),
        cycle = 250,
        days = 90
    )

    a.create(
        serial_no='101',
        name='101',
        asset_type='Assembly',
        hour = Hour(120,0),
        cycle = 250,
        days = 90
    )

    a.update(
        serial_no = 101,
        hour = '121:30',
        cycle = 251
    )
