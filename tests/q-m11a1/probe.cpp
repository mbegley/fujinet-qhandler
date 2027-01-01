#include "CsvReader.h"
#include <iostream>
#include <fstream>
#include <random>
int main(int argc, char **argv) {
    std::mt19937 generator(422);
    for(int i=1;i<argc;++i){
        std::ifstream input(argv[i],std::ios::binary);
        Csv::Reader reader(',',static_cast<Csv::Encoding>(i-1),[](const auto &row,auto at) {
            std::cout<<at.record<<' '<<at.line<<' '<<at.offset;
            for(auto &cell:row){
                std::cout<<' '<<cell.text.size()<<':';
                std::cout<<cell.text;
            }
            std::cout<<'\n';
            return Csv::Error::None;
        });
        char data[97];
        while(input){
            input.read(data,1+generator()%sizeof(data));
            if(reader.feed({data,size_t(input.gcount())})!=Csv::Error::None) return 1;
        }
        if(reader.finish()!=Csv::Error::None) return 2;
    }
}
